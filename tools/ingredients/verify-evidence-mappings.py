"""Repeat every live mapping check under the current release receipt directory."""
import importlib.util
from pathlib import Path
import tempfile


def module(name, filename):
    spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name(filename))
    result=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


if __name__=='__main__':
    demo=module('verify_service','verify-evidence-rules-live.py')
    demo.login('chef_minh')
    verify=module('mapping','verify-live-mappings.py')
    verify.OUT=demo.OUT/'mapping-live'
    with tempfile.TemporaryDirectory() as private:
        verify.PRIVATE=Path(private)
        (verify.PRIVATE/'access-token.txt').write_text(demo.demo.TOKEN,encoding='utf-8')
        verify.main()

