import ast
import base64
import importlib.util
import json
from pathlib import Path
import re
from types import SimpleNamespace
import unittest

from fastapi import FastAPI, Header, Path as ParamPath, Request, Response
from fastapi.testclient import TestClient

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location('smproxy_headers', ROOT / 'app/subscription/smproxy_headers.py')
metadata = importlib.util.module_from_spec(spec)
spec.loader.exec_module(metadata)


class HeadersTest(unittest.TestCase):
    def test_isolation_validation_and_encoding(self):
        configured = metadata.parse_smproxy_headers(json.dumps(
            {'announce': 'Привет\nМир', 's-dns': 'off', 's-hide-protocol': ''}))
        original = {'subscription-userinfo': 'download=7; total=100', 'support-url': 'https://old.example'}
        result = metadata.smproxy_response_headers(original, 'SMProxy/3.0/Android', configured)
        self.assertEqual(result['subscription-userinfo'], original['subscription-userinfo'])
        self.assertEqual(base64.b64decode(result['announce'][7:]).decode(), 'Привет\nМир')
        self.assertEqual(result['s-dns'], 'off')
        self.assertEqual(result['s-hide-protocol'], '')
        self.assertNotIn('announce', original)
        for ua in ['Happ/4', 'Mozilla/5 SMProxy/3', 'NotSMProxy/1']:
            self.assertEqual(metadata.smproxy_response_headers(original, ua, configured), original)
        for invalid in [[], {'X-HWID-Limit': 'false'}, {'subscription-userinfo': 'forged'},
                        {'s-dns': '\r\nInjected: yes'}, {'s-dns': 0}, {'s-dns': 'x' * 8193},
                        {'S-DNS': 'off', 's-dns': 'auto'}]:
            with self.subTest(invalid=str(invalid)[:60]), self.assertRaises(ValueError):
                metadata.parse_smproxy_headers(json.dumps(invalid))

    def test_real_route_functions_emit_headers_on_both_paths(self):
        # Compile the actual handlers without starting Xray/DB; auth/user and generator are fixtures.
        tree = ast.parse((ROOT / 'app/routers/subscription.py').read_text())
        names = {'get_subscription_user_info', 'user_subscription', 'user_subscription_with_client_type'}
        functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
        for fn in functions:
            fn.decorator_list = []
            fn.args.defaults = []
            fn.args.kw_defaults = [None for _ in fn.args.kw_defaults]
            for arg in fn.args.args:
                arg.annotation = None
            fn.returns = None
        headers = metadata.parse_smproxy_headers('{"s-providerid":"issued-fixture","announce":"News"}')
        env = dict(re=re, Response=Response, smproxy_headers=headers,
                   smproxy_response_headers=metadata.smproxy_response_headers,
                   SUB_SUPPORT_URL='https://support.example', SUB_PROFILE_TITLE='Fixture', SUB_UPDATE_INTERVAL='12',
                   encode_title=lambda s: s, crud=SimpleNamespace(update_user_sub=lambda *a: None),
                   UserResponse=SimpleNamespace(model_validate=lambda u: u),
                   generate_subscription=lambda **kw: 'fixture-body',
                   client_config={'v2ray': dict(config_format='v2ray', media_type='text/plain', as_base64=True, reverse=False)})
        for flag in ['USE_CUSTOM_JSON_DEFAULT', 'USE_CUSTOM_JSON_FOR_V2RAYN', 'USE_CUSTOM_JSON_FOR_V2RAYNG',
                     'USE_CUSTOM_JSON_FOR_HAPP', 'USE_CUSTOM_JSON_FOR_STREISAND', 'USE_CUSTOM_JSON_FOR_NPVTUNNEL']:
            env[flag] = False
        exec(compile(ast.Module(body=functions, type_ignores=[]), '<actual-subscription-handlers>', 'exec'), env)
        user = SimpleNamespace(username='fixture', used_traffic=7, data_limit=100, expire=123)
        app = FastAPI()

        @app.get('/sub/token')
        def automatic(request: Request):
            return env['user_subscription'](request, None, user, request.headers.get('user-agent', ''), 'none')

        @app.get('/sub/token/v2ray')
        def explicit(request: Request):
            return env['user_subscription_with_client_type'](request, user, 'v2ray', None, request.headers.get('user-agent', ''))

        with TestClient(app) as client:
            for path in ['/sub/token', '/sub/token/v2ray']:
                for ua, expected in [('SMProxy/3.0/Android', True), ('smproxy/0.1/BrowserFirefox', True), ('Happ/4', False)]:
                    with self.subTest(path=path, ua=ua):
                        response = client.get(path, headers={'User-Agent': ua})
                        self.assertEqual(response.status_code, 200)
                        self.assertEqual(response.text, 'fixture-body')
                        self.assertIn('download=7', response.headers['subscription-userinfo'])
                        self.assertEqual(response.headers.get('s-providerid'), 'issued-fixture' if expected else None)
                        self.assertEqual(response.headers.get('announce'), 'News' if expected else None)
