"""Kalan pytest testlerini GitHub Actions açıklaması olarak yazar."""
import sys
import xml.etree.ElementTree as ET

for case in ET.parse(sys.argv[1]).iter("testcase"):
    for problem in list(case.findall("failure")) + list(case.findall("error")):
        text = f"{case.get('classname')}::{case.get('name')}\n{(problem.text or '')[-1500:]}"
        print("::error::" + text.replace("%", "%25").replace("\r", "").replace("\n", "%0A"))
