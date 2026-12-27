"""Synthetic mocks, no token creation, no production access."""
import os,socket,sys,types,pytest
assert sorted(n for _,n in socket.if_nameindex())==['lo']
assert os.environ['PP_STAGING']=='1' and '/pp_phase0_20261217/stage/instance/stage.db' in os.environ['DATABASE_URL']
import test_phase0 as h
import routes_helpers as rh
from services import lsat_service as lsat

def test_unconfigured_key_not_stable(monkeypatch):
    for k in ['JWT_SECRET_KEY','SESSION_SECRET']:
        monkeypatch.delenv(k,raising=False)
    first,second = rh._derive_jwt_secret(),rh._derive_jwt_secret()
    assert len(first)>=32 and len(second)>=32 and first!=second

def test_key_separation(monkeypatch):
    monkeypatch.setenv("SESSION_SECRET","a"*64)
    monkeypatch.delenv("JWT_SECRET_KEY",raising=False)
    first=rh._derive_jwt_secret()
    assert len(first)>=32 and first!="a"*64 and first==rh._derive_jwt_secret()
    monkeypatch.setenv("JWT_SECRET_KEY","b"*64)
    assert rh._derive_jwt_secret()=="b"*64
    monkeypatch.setenv("JWT_SECRET_KEY","c"*64)
    assert rh._derive_jwt_secret()=="c"*64

def test_reject_short_configuration(monkeypatch):
    monkeypatch.setenv('JWT_SECRET_KEY','short')
    assert len(rh._derive_jwt_secret())>=32

@pytest.mark.parametrize("auth",["","Bearer incomplete","Unknown token"])
def test_incomplete_identity_rejected(auth):
    @rh._jwt_required
    def inert(**kw):return 'unexpected',204
    with h.app.test_request_context('/',headers={"Authorization":auth}):
        assert inert()[1]==401
        assert not lsat._bearer_is_valid(auth)

@pytest.mark.parametrize('case',['expired','invalid','free','unknown_tier','missing_tier'])
def test_verifier_errors_and_role_deny(monkeypatch,case):
    @rh._jwt_required
    def inert(**kw):return 'unexpected',204
    def dec(*args,**kwargs):
        if case=='expired':raise rh._jwt.ExpiredSignatureError
        if case=='invalid':raise rh._jwt.InvalidTokenError
        return {} if case=='missing_tier' else {'tier':case}
    monkeypatch.setattr(rh._jwt,'decode',dec)
    with h.app.test_request_context('/',headers={"Authorization":"Bearer synthetic"}):
        assert inert()[1]==(401 if case in ['expired','invalid'] else 403)
        assert lsat._bearer_is_valid('synthetic') is False

def test_subscriber_db_error_fails_closed(monkeypatch):
    def unavailable(**kw):raise RuntimeError('mock')
    monkeypatch.setattr(h.models,'ApiSubscriber',types.SimpleNamespace(query=types.SimpleNamespace(filter_by=unavailable)))
    assert lsat._bearer_is_valid('pp_live_synthetic_fixture') is False
@pytest.mark.parametrize('case',['missing_site','missing_secret','timeout','invalid_json','rejected'])
def test_provider_faults(monkeypatch,case):
    monkeypatch.delenv('TURNSTILE_DISABLED',raising=False)
    for k in ['TURNSTILE_SECRET_KEY','TURNSTILE_SITE_KEY']:
        monkeypatch.setenv(k,'synthetic')
    if case.startswith('missing_'):monkeypatch.delenv('TURNSTILE_'+case[8:].upper()+'_KEY')
    called=[]
    def fake(*a,**kw):
        called.append(True)
        if case=='timeout':raise TimeoutError()
        if case=='invalid_json':return types.SimpleNamespace(json=lambda:None)
        return types.SimpleNamespace(json=lambda:{'success':False})
    monkeypatch.setattr(rh.requests,'post',fake)
    assert h._verify('stub') is False
    assert bool(called)==(not case.startswith('missing_'))

