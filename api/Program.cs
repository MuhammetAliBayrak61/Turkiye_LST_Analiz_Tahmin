using Npgsql;
using System.Diagnostics;
using System.Text.Json;
using Microsoft.AspNetCore.RateLimiting;
using Microsoft.AspNetCore.ResponseCompression;
using System.Threading.RateLimiting;

var builder = WebApplication.CreateBuilder(args);
var configuredConnection = builder.Configuration.GetConnectionString("Lst");
NpgsqlConnectionStringBuilder cs;
if (!string.IsNullOrWhiteSpace(configuredConnection))
    cs = new NpgsqlConnectionStringBuilder(configuredConnection);
else if (!string.IsNullOrWhiteSpace(Environment.GetEnvironmentVariable("LST_DB_PASSWORD_FILE")))
{
    var password = File.ReadAllText(Environment.GetEnvironmentVariable("LST_DB_PASSWORD_FILE")!).TrimEnd('\r', '\n');
    cs = new NpgsqlConnectionStringBuilder {
        Host = Environment.GetEnvironmentVariable("LST_DB_HOST") ?? "db",
        Port = int.TryParse(Environment.GetEnvironmentVariable("LST_DB_PORT"), out var port) ? port : 5432,
        Database = Environment.GetEnvironmentVariable("LST_DB_NAME") ?? "lst",
        Username = Environment.GetEnvironmentVariable("LST_DB_USER") ?? "lst",
        Password = password
    };
}
else throw new InvalidOperationException("ConnectionStrings__Lst veya LST_DB_PASSWORD_FILE gerekli.");
cs.Timeout = 3;
cs.CommandTimeout = 10;
cs.IncludeErrorDetail = false;
builder.Services.AddSingleton(NpgsqlDataSource.Create(cs.ConnectionString));
builder.Services.AddProblemDetails();
builder.Services.Configure<RouteHandlerOptions>(o => o.ThrowOnBadRequest = true);
builder.Services.AddResponseCompression(o => { o.EnableForHttps = true; o.MimeTypes = ResponseCompressionDefaults.MimeTypes.Concat(["application/json"]); });
builder.Services.AddRateLimiter(options => {
    options.RejectionStatusCode = 429;
    options.OnRejected = async (context, token) => {
        context.HttpContext.Response.Headers.RetryAfter = "60";
        await Results.Problem(statusCode:429,title:"İstek sınırına ulaşıldı",detail:"Bir dakika sonra yeniden deneyin.").ExecuteAsync(context.HttpContext);
    };
    options.AddPolicy("read", ctx => RateLimitPartition.GetFixedWindowLimiter(ctx.Connection.RemoteIpAddress?.ToString() ?? "local",
        _ => new FixedWindowRateLimiterOptions { PermitLimit = 180, Window = TimeSpan.FromMinutes(1), QueueLimit = 0 }));
});
var app = builder.Build();
app.UseResponseCompression();
app.Use(async (ctx, next) => {
    var timer = Stopwatch.StartNew();
    try { await next(); }
    catch (Exception e) when (e is NpgsqlException or TimeoutException or System.Net.Sockets.SocketException) {
        if (!ctx.Response.HasStarted) {
            ctx.Response.Clear();
            await Results.Problem(statusCode:503, title:"Veri hizmetine ulaşılamıyor", detail:"Lütfen daha sonra yeniden deneyin.").ExecuteAsync(ctx);
        }
        app.Logger.LogWarning("Database request failed: {ErrorType}", e.GetType().Name);
    }
    catch (BadHttpRequestException) {
        if (!ctx.Response.HasStarted) { ctx.Response.Clear(); await Results.Problem(statusCode:400,title:"Geçersiz istek").ExecuteAsync(ctx); }
    }
    finally { app.Logger.LogInformation("{Method} {Path} {Status} {ElapsedMs}ms", ctx.Request.Method, ctx.Request.Path, ctx.Response.StatusCode, timer.ElapsedMilliseconds); }
});
app.Use(async (ctx,next) => {
    ctx.Response.OnStarting(() => {
        ctx.Response.Headers["X-Content-Type-Options"]="nosniff";
        ctx.Response.Headers["Referrer-Policy"]="no-referrer";
        ctx.Response.Headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' blob:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'";
        return Task.CompletedTask;
    });
    await next();
});
app.UseRateLimiter();
app.UseDefaultFiles();
app.UseStaticFiles();
app.MapGet("/health/live", () => Results.Ok(new { status="alive" }));
app.MapGet("/health", async (NpgsqlDataSource db, CancellationToken stop) => {
    await using var cmd=db.CreateCommand("SELECT release_id FROM lst_active_release WHERE singleton=true");
    var id=await cmd.ExecuteScalarAsync(stop);
    return id is string ? Results.Ok(new { status="ready", release_id=id }) : Results.Problem(statusCode:503,title:"Etkin yayın bulunamadı");
});
var api = app.MapGroup("/api").RequireRateLimiting("read");
static string? StatusString(JsonElement item, string name, int maxLength = 128) =>
    item.ValueKind == JsonValueKind.Object && item.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String &&
    value.GetString() is { Length: <= 128 } text && text.Length <= maxLength ? text : null;
static bool IsSha256(string? value) => value is { Length: 64 } && value.All(Uri.IsHexDigit);
static object ReadPipelineStatus()
{
    var path = Environment.GetEnvironmentVariable("LST_UPDATE_STATUS_PATH");
    if (string.IsNullOrWhiteSpace(path)) return new { state = "not_configured" };
    try
    {
        var info = new FileInfo(path);
        if (!info.Exists) return new { state = "not_started" };
        if (info.Length > 65536) return new { state = "unavailable", reason = "status_too_large" };
        using var document = JsonDocument.Parse(File.ReadAllBytes(path), new JsonDocumentOptions { MaxDepth = 16 });
        var root = document.RootElement;
        if (root.ValueKind != JsonValueKind.Object || !root.TryGetProperty("schema_version", out var schema) ||
            !schema.TryGetInt32(out var schemaVersion) || schemaVersion != 1)
            return new { state = "unavailable", reason = "status_schema_invalid" };
        var safe = new Dictionary<string, object?>
        {
            ["state"] = StatusString(root, "state", 32) ?? "unknown",
            ["phase"] = StatusString(root, "phase", 32),
            ["updated_at"] = StatusString(root, "updated_at", 64),
            ["run_id"] = StatusString(root, "run_id", 100)
        };
        if (root.TryGetProperty("failure", out var failure) && failure.ValueKind == JsonValueKind.Object)
            safe["failure"] = new { phase = StatusString(failure, "phase", 32), error_type = StatusString(failure, "error_type", 80) };
        if (root.TryGetProperty("last_successful_candidate", out var candidate) && candidate.ValueKind == JsonValueKind.Object)
        {
            var candidateStatus = new Dictionary<string, object?>
            {
                ["release_id"] = StatusString(candidate, "release_id", 128),
                ["prepared_at"] = StatusString(candidate, "prepared_at", 64),
                ["last_observation_date"] = StatusString(candidate, "last_observation_date", 10),
                ["source_sha256"] = IsSha256(StatusString(candidate, "source_sha256", 64)) ? StatusString(candidate, "source_sha256", 64) : null,
                ["candidate_only"] = true
            };
            if (candidate.TryGetProperty("latest_quality", out var quality) && quality.ValueKind == JsonValueKind.Object)
            {
                var cleanQuality = new Dictionary<string, object?>
                {
                    ["date"] = StatusString(quality, "date", 10)
                };
                foreach (var field in new[] { "total_cities", "valid_cities", "masked_cities" })
                    if (quality.TryGetProperty(field, out var number) && number.TryGetInt32(out var parsed) && parsed >= 0)
                        cleanQuality[field] = parsed;
                if (quality.TryGetProperty("mean_valid_fraction", out var fraction) && fraction.TryGetDouble(out var parsedFraction) && double.IsFinite(parsedFraction) && parsedFraction is >= 0 and <= 1)
                    cleanQuality["mean_valid_fraction"] = parsedFraction;
                candidateStatus["latest_quality"] = cleanQuality;
            }
            if (candidate.TryGetProperty("model_versions", out var versions) && versions.ValueKind == JsonValueKind.Object)
            {
                var cleanVersions = new Dictionary<string, string>();
                foreach (var model in new[] { "LSTM", "XGBoost" })
                    if (IsSha256(StatusString(versions, model, 64))) cleanVersions[model] = StatusString(versions, model, 64)!;
                candidateStatus["model_versions"] = cleanVersions;
            }
            if (candidate.TryGetProperty("forecast_ledger", out var ledger) && ledger.ValueKind == JsonValueKind.Object)
            {
                var cleanLedger = new Dictionary<string, object?>();
                foreach (var field in new[] { "forecast_rows_total", "forecast_rows_added", "outcomes_total", "outcomes_added" })
                    if (ledger.TryGetProperty(field, out var number) && number.TryGetInt32(out var count) && count >= 0)
                        cleanLedger[field] = count;
                foreach (var field in new[] { "forecasts_sha256", "outcomes_sha256" })
                    if (IsSha256(StatusString(ledger, field, 64)))
                        cleanLedger[field] = StatusString(ledger, field, 64);
                candidateStatus["forecast_ledger"] = cleanLedger;
            }
            safe["last_successful_candidate"] = candidateStatus;
        }
        return safe;
    }
    catch (Exception error) when (error is IOException or UnauthorizedAccessException or JsonException or InvalidOperationException)
    {
        return new { state = "unavailable", reason = "status_read_failed" };
    }
}

api.MapGet("/daily-forecasts", async (HttpContext ctx, NpgsqlDataSource db, CancellationToken stop) => {
    ctx.Response.Headers.CacheControl = "no-store";
    var status = Environment.GetEnvironmentVariable("LST_UPDATE_STATUS_PATH");
    if (string.IsNullOrEmpty(status)) return Results.NoContent();
    var path = Path.Combine(Path.GetDirectoryName(status)!, "daily.json");
    if (!File.Exists(path) || new FileInfo(path).Length > 512000) return Results.NoContent();
    await using var cmd = db.CreateCommand("""
        SELECT a.release_id, (r.metadata->'platform')::text
        FROM lst_active_release a JOIN lst_release r ON a.release_id=r.id WHERE a.singleton
        """);
    await using var rows = await cmd.ExecuteReaderAsync(stop);
    if (!await rows.ReadAsync(stop)) return Results.NoContent();
    using var platform = JsonDocument.Parse(rows.GetString(1));
    using var file = JsonDocument.Parse(await File.ReadAllBytesAsync(path,stop));
    var data = file.RootElement;
    if (data.GetProperty("source").GetString()!=platform.RootElement.GetProperty("data_sha256").GetString()
        || data.GetProperty("rows").GetArrayLength()!=324) return Results.NoContent();
    foreach (var model in new[]{"LSTM","XGBoost"})
        if (data.GetProperty("versions").GetProperty(model).GetString()!=
            platform.RootElement.GetProperty("model_versions").GetProperty(model).GetString())
            return Results.NoContent();
    return Results.Ok(new {release=rows.GetString(0), forecasts=data.Clone()});
});
api.MapGet("/platform-status", async (NpgsqlDataSource db, CancellationToken stop) => {
    const string query = """
        SELECT a.release_id,r.created_at,r.metadata::text
        FROM lst_active_release a JOIN lst_release r ON a.release_id=r.id
        WHERE a.singleton=true
        """;
    await using var cmd = db.CreateCommand(query);
    await using var rows = await cmd.ExecuteReaderAsync(stop);
    if (!await rows.ReadAsync(stop)) return Results.Problem(statusCode:503,title:"Etkin yayın bulunamadı");
    var releaseId = rows.GetString(0);
    var releaseCreatedAt = rows.GetDateTime(1);
    var metadata = JsonDocument.Parse(rows.GetString(2)).RootElement.Clone();
    return Results.Ok(new {
        active_release_id = releaseId,
        active_release_created_at = releaseCreatedAt,
        active_release = metadata,
        update_pipeline = ReadPipelineStatus()
    });
});
// Every response selects one release in one SQL statement; no mutable latest-row joins.
const string active = " FROM lst_release_province p JOIN lst_active_release a ON a.release_id=p.release_id ";
api.MapGet("/atlas", async (HttpContext ctx, NpgsqlDataSource db, CancellationToken stop) => {
    const string query="""
        SELECT jsonb_build_object('release',r.metadata,'regions','{}'::jsonb,'features',
        (SELECT jsonb_agg(jsonb_build_object('type','Feature','properties',jsonb_build_object('name',p.name,'observation',p.result->'provinceHistory'->-1),'geometry',ST_AsGeoJSON(p.geom)::jsonb) ORDER BY p.name)
        FROM lst_release_province p WHERE p.release_id=r.id))::text
        FROM lst_active_release a JOIN lst_release r ON a.release_id=r.id
        """;
    await using var cmd=db.CreateCommand(query);
    var value=await cmd.ExecuteScalarAsync(stop) as string;
    return value is null ? Results.Problem(statusCode:503,title:"Etkin yayın bulunamadı") : Results.Text(value,"application/json");
});
api.MapGet("/iller", async (NpgsqlDataSource db, CancellationToken stop) => {
    await using var cmd=db.CreateCommand("SELECT p.name"+active+"ORDER BY p.name");
    await using var rows=await cmd.ExecuteReaderAsync(stop);
    var names=new List<string>(); while(await rows.ReadAsync(stop))names.Add(rows.GetString(0));
    return names.Count==0 ? Results.Problem(statusCode:503,title:"Etkin yayın bulunamadı") : Results.Ok(names);
});
api.MapGet("/iller/{name}", async (string name, string? release, HttpContext ctx, NpgsqlDataSource db, CancellationToken stop) => {
    if (name.Length>80 || release?.Length>256) return Results.Problem(statusCode:400,title:"Geçersiz il adı veya yayın");
    await using var cmd=db.CreateCommand("SELECT p.result::text,a.release_id FROM lst_active_release a LEFT JOIN lst_release_province p ON p.release_id=a.release_id AND p.name=$1 WHERE a.singleton=true");
    cmd.Parameters.AddWithValue(name);
    await using var rows=await cmd.ExecuteReaderAsync(stop);
    if (!await rows.ReadAsync(stop)) return Results.Problem(statusCode:503,title:"Etkin yayın bulunamadı");
    if (release is not null && release!=rows.GetString(1)) return Results.Problem(statusCode:409,title:"Yayın değişti; sayfayı yenileyin");
    if (rows.IsDBNull(0)) return Results.Problem(statusCode:404,title:"İl bulunamadı");
    ctx.Response.Headers["X-LST-Release"]=rows.GetString(1);
    return Results.Text(rows.GetString(0),"application/json");
});
api.MapGet("/konum", async (double? lon, double? lat, NpgsqlDataSource db, CancellationToken stop) => {
    if(lon is null||lat is null||!double.IsFinite(lon.Value)||!double.IsFinite(lat.Value)||Math.Abs(lat.Value)>90||Math.Abs(lon.Value)>180)
        return Results.Problem(statusCode:400,title:"Geçersiz koordinat",detail:"lon -180..180, lat -90..90 olmalı.");
    await using var cmd=db.CreateCommand("SELECT p.name"+active+"WHERE ST_Covers(p.geom,ST_SetSRID(ST_MakePoint($1,$2),4326)) ORDER BY p.name LIMIT 1");
    cmd.Parameters.AddWithValue(lon.Value);cmd.Parameters.AddWithValue(lat.Value);
    return await cmd.ExecuteScalarAsync(stop) is string city?Results.Ok(city):Results.Problem(statusCode:404,title:"Konum kapsam dışında");
});
api.MapGet("/tahmin-katmani", async (string? release, bool? includeArchive, HttpContext ctx, NpgsqlDataSource db, CancellationToken stop) => {
    const string query="""
        SELECT a.release_id,(SELECT COALESCE(jsonb_agg(run ORDER BY p.name),'[]'::jsonb)::text
        FROM lst_release_province p CROSS JOIN LATERAL jsonb_array_elements(p.result->'runs') AS item(run)
        WHERE p.release_id=a.release_id AND run->>'mode'='province' AND (
            run->>'publishable'='true' OR
            (@includeArchive AND run->>'is_archived'='true'
             AND (run->>'recent_n')::numeric >= 4 AND (run->>'n')::numeric >= 12
             AND (run->>'prediction')::numeric BETWEEN -50 AND 85)))
        FROM lst_active_release a WHERE singleton=true
        """;
    if (release?.Length>256) return Results.Problem(statusCode:400,title:"Geçersiz yayın");
    await using var cmd=db.CreateCommand(query);
    cmd.Parameters.AddWithValue("includeArchive",includeArchive ?? false);
    await using var rows=await cmd.ExecuteReaderAsync(stop);
    if(!await rows.ReadAsync(stop))return Results.Problem(statusCode:503,title:"Etkin yayın bulunamadı");
    if(release is not null && release!=rows.GetString(0))return Results.Problem(statusCode:409,title:"Yayın değişti; sayfayı yenileyin");
    ctx.Response.Headers["X-LST-Release"]=rows.GetString(0);
    return Results.Text(rows.GetString(1),"application/json");
});
app.Run();
public partial class Program { }
