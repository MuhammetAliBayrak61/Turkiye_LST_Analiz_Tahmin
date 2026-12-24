using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Xunit;
using System.Net;
using System.Text.Json;

public class ContractTests : IClassFixture<WebApplicationFactory<Program>>
{
    readonly HttpClient client;
    public ContractTests(WebApplicationFactory<Program> app) {
        Environment.SetEnvironmentVariable("ConnectionStrings__Lst","Host=127.0.0.1;Port=1;Username=unavailable;Database=unavailable;Timeout=1");
        client=app.WithWebHostBuilder(builder=>builder.ConfigureAppConfiguration((_,config)=>config.AddInMemoryCollection(
            new Dictionary<string,string?> { ["ConnectionStrings:Lst"]="Host=127.0.0.1;Port=1;Username=unavailable;Database=unavailable;Timeout=1" }))).CreateClient();
    }
    [Fact] public async Task LivenessDoesNotRequireDatabase() {
        var r=await client.GetAsync("/health/live"); Assert.Equal(HttpStatusCode.OK,r.StatusCode);
    }
    [Fact] public async Task MissingDatabaseReturnsControlledProblem() {
        var r=await client.GetAsync("/health"); Assert.Equal(HttpStatusCode.ServiceUnavailable,r.StatusCode);
        Assert.Equal("application/problem+json",r.Content.Headers.ContentType?.MediaType);
        var json=JsonDocument.Parse(await r.Content.ReadAsStringAsync());Assert.Equal(503,json.RootElement.GetProperty("status").GetInt32());
    }
    [Fact] public async Task UnresolvableDatabaseHostReturnsControlledProblem() {
        // Compose ağında durmuş veritabanının adı çözümlenmez; .invalid bu durumu ağ olmadan üretir.
        using var app=new WebApplicationFactory<Program>().WithWebHostBuilder(builder=>builder.ConfigureServices(services=>
            services.AddSingleton(Npgsql.NpgsqlDataSource.Create("Host=db.invalid;Username=unavailable;Database=unavailable;Timeout=1"))));
        var r=await app.CreateClient().GetAsync("/api/iller"); Assert.Equal(HttpStatusCode.ServiceUnavailable,r.StatusCode);
        Assert.Equal("application/problem+json",r.Content.Headers.ContentType?.MediaType);
    }
    [Theory] [InlineData("/api/konum?lat=91&lon=30")] [InlineData("/api/konum?lat=20&lon=181")] [InlineData("/api/konum")] [InlineData("/api/konum?lat=abc&lon=30")]
    public async Task InvalidCoordinatesAreRejectedBeforeDatabase(string path) {
        var r=await client.GetAsync(path);Assert.Equal(HttpStatusCode.BadRequest,r.StatusCode);
        Assert.Equal("application/problem+json",r.Content.Headers.ContentType?.MediaType);
    }
    [Fact] public async Task DailyForecastsAreEmptyWithoutConfiguredStatus() {
        Assert.Null(Environment.GetEnvironmentVariable("LST_UPDATE_STATUS_PATH"));
        var r=await client.GetAsync("/api/daily-forecasts");
        Assert.Equal(HttpStatusCode.NoContent,r.StatusCode);
        Assert.True(r.Headers.CacheControl?.NoStore);
    }
    [Fact] public async Task OverlongProvinceNameIsRejectedBeforeDatabase() {
        var name=new string('x',81);
        var r=await client.GetAsync("/api/iller/"+name);
        Assert.Equal(HttpStatusCode.BadRequest,r.StatusCode);
        Assert.Equal("application/problem+json",r.Content.Headers.ContentType?.MediaType);
    }
    [Fact] public async Task OverlongReleaseSelectorsAreRejectedBeforeDatabase() {
        var release=new string('x',257);
        foreach(var path in new[]{"/api/iller/Antalya?release="+release,"/api/tahmin-katmani?release="+release}) {
            var r=await client.GetAsync(path);
            Assert.Equal(HttpStatusCode.BadRequest,r.StatusCode);
            Assert.Equal("application/problem+json",r.Content.Headers.ContentType?.MediaType);
        }
    }
}
