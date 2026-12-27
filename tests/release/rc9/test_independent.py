"""Additional Phase 0 acceptance checks with isolated synthetic users and inert endpoints."""
import socket, os, sys, types, importlib.util
import pytest
assert sorted(n for _,n in socket.if_nameindex()) == ["lo"]
assert os.environ['PP_STAGING']=='1' and '/pp_phase0_20261217/stage/instance/stage.db' in os.environ['DATABASE_URL']
import test_phase0 as harness
from test_phase0 import app, users, client_as, HTTPS, GOOD_TOKEN, gen_stub, _restore_process_state

@pytest.mark.parametrize("method",["HEAD","GET","PUT","PATCH","DELETE","OPTIONS"])
def test_no_action_on_unapproved_methods(method,gen_stub):
    c=client_as(cf_ip=harness._ip())
    r=c.open('/api/trigger-automation',method=method,base_url=HTTPS)
    assert r.status_code==(200 if method=='OPTIONS' else 405) and not gen_stub

def test_bad_csrf_trigger(users,gen_stub):
    c=client_as("admin",users,cf_ip=harness._ip())
    r=c.post('/api/trigger-automation',headers={"X-CSRF-Token":"mismatch"},base_url=HTTPS)
    assert r.status_code in (400,403) and not gen_stub

@pytest.mark.parametrize("path",['/api/sarah-briefing/generate','/api/tweet-new-node'])
@pytest.mark.parametrize("token",['','mismatch','csrf-admin'],ids=['missing','mismatched','valid'])
def test_admin_write_requires_csrf(monkeypatch,path,token,users):
    calls=[]
    def stop_at_guard(*args,**kwargs):
        calls.append("guard exit")
        return None
    monkeypatch.setattr(sys.modules["services.briefing_engine"].briefing_engine,"generate_daily_brief",stop_at_guard)
    real=importlib.util.spec_from_file_location
    def before_loader(name,location=None,*a,**kw):
        if "x_service" in str(location):
            calls.append('guard exit')
            raise harness.Tripwire("inert")
        return real(name,location,*a,**kw)
    monkeypatch.setattr(importlib.util,'spec_from_file_location',before_loader)
    c=client_as("admin",users,cf_ip=harness._ip())
    r=c.post(path,headers={"X-CSRF-Token":token} if token else {},base_url=HTTPS,json={})
    print("guard_check",path,"session_valid" if token=="csrf-admin" else ("invalid" if token else "absent"),r.status_code,len(calls))
    if token=="csrf-admin":
        assert len(calls)==1
    else:
        assert not calls and r.status_code in [400,403]

@pytest.mark.parametrize("case",['pass','missing_csrf','bad_csrf','provider_down','no_keys','wrong_hostname','wrong_action'])
def test_admin_login_gate(users,monkeypatch,case):
    monkeypatch.delenv("TURNSTILE_DISABLED",raising=False)
    for key in ["TURNSTILE_SECRET_KEY","TURNSTILE_SITE_KEY"]:
        if case=="no_keys":
            monkeypatch.delenv(key,raising=False)
        else:
            monkeypatch.setenv(key,"synthetic-only")
    def fake(*a,**kw):
        if case=="provider_down":raise ConnectionError("stub")
        # web1: a realistic siteverify reply carries hostname + action (Cloudflare always returns both);
        # the two negative cases prove the hostname/action binding still rejects a mismatched token.
        host="evil.example" if case=="wrong_hostname" else "protocolpulse.io"
        action="newsletter" if case=="wrong_action" else "login"
        return types.SimpleNamespace(json=lambda:{"success":True,"hostname":host,"action":action})
    monkeypatch.setattr(harness.routes_helpers.requests,'post',fake)
    c=client_as(cf_ip=harness._ip())
    assert c.get("/login",base_url=HTTPS).status_code==200
    with c.session_transaction(base_url=HTTPS) as s: csrf=s["csrf_token"]
    data={"username":users["admin"][1],"password":"correct horse battery staple","cf-turnstile-response":"stub"}
    if case!="missing_csrf":data["csrf_token"]="wrong" if case=="bad_csrf" else csrf
    r=c.post('/login',base_url=HTTPS,data=data)
    with c.session_transaction(base_url=HTTPS) as s:logged_in=s.get('_user_id')==str(users["admin"][0])
    print("login_check",case,r.status_code,logged_in)
    assert logged_in==(case=='pass')
    if case=='pass':assert r.status_code==302 and r.location.endswith('/admin')

@pytest.mark.parametrize("peer,cf,expected",[
    ('127.0.0.1','203.0.113.8, 203.0.113.9','127.0.0.1'),
    ('192.0.2.1','203.0.113.8','192.0.2.1'),
    ('127.0.0.1','203.0.113.8','203.0.113.8')])
def test_proxy_boundary(peer,cf,expected):
    with app.test_request_context("/",environ_base={"REMOTE_ADDR":peer},headers={"CF-Connecting-IP":cf}):
        assert harness.app_module.client_ip()==expected

