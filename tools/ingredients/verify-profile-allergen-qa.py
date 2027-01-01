"""Run the real Mongo-mapping/profile-provider unit tests in the cached JDK stage."""
import json
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[3]
PRIVATE=ROOT/'.local-demo-20261231/private/deterministic-guidance-audit-20270101'
OUT=ROOT/'output/deterministic-guidance-audit-20270101'

def main():
    with (PRIVATE/'profile-qa-build.log').open('w',encoding='utf-8') as log:
        subprocess.run(['docker','build','--target','build','--progress=plain','-f','Dockerfile.deterministic-guidance',
            '-t','chefkix-local-demo-java-qa:guidance-v2','.'],cwd=ROOT/'.local-demo-20261231/chefkix-monolith',
            stdout=log,stderr=subprocess.STDOUT,check=True)
    command='./mvnw -B -pl identity -am -Dtest=UserProfileAllergenMappingTest,ProfileProviderPantryRestrictionsTest -Dsurefire.failIfNoSpecifiedTests=false test'
    with (PRIVATE/'profile-java-tests.log').open('w',encoding='utf-8') as log:
        subprocess.run(['docker','run','--rm','--memory','1024m','--cpus','1','--entrypoint','/bin/sh',
            '-e','MAVEN_OPTS=-Xmx512m','chefkix-local-demo-java-qa:guidance-v2','-c',command],
            stdout=log,stderr=subprocess.STDOUT,check=True)
    text=(PRIVATE/'profile-java-tests.log').read_text(encoding='utf-8')
    rows=re.findall(r'Tests run: (\d+), Failures: (\d+), Errors: (\d+), Skipped: (\d+), Time elapsed: [^\r\n]+ -- in ([^\r\n]+)',text)
    assert rows and all(int(r[1])==0 and int(r[2])==0 and int(r[3])==0 for r in rows)
    value=dict(testsPassed=sum(int(r[0]) for r in rows),classes=[r[4] for r in rows],scope='Missing/null allergen flags differ from an explicit saved empty list; saved profile provider boundaries.')
    (OUT/'profile-java-qa.json').write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(value))

if __name__=='__main__':main()
