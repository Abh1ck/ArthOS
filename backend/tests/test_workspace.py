from datetime import timedelta
from io import BytesIO
from zoneinfo import ZoneInfo
from PIL import Image
from sqlalchemy import select

from app.db.base import utc_now
from app.models import AuditLog, Customer
from tests.test_api_v1 import api_client, _auth


def test_owner_isolation(api_client):
    client,_,_,demo=api_client
    base="/api/v1"
    def post(path, data):
        return client.post(base+path,json=data)
    creds=dict(email="Test.user@example.org",password="A long test pass")
    profile=dict(name="Asha",shop="Store",language="Kannada",phone="9911223344")
    r=post("/auth/register",dict(**creds,profile=profile))
    assert r.status_code==201,r.text
    token=r.json()["access_token"]
    assert post("/auth/register",dict(email=creds["email"].upper(),password=creds["password"],profile=profile)).status_code==409
    client.headers.update(_auth(token))
    assert client.get(base+"/dues").json()==[]
    assert client.get(base+"/analysis/finance").json()["week"]["cash_balance_paise"]==0
    assert client.get(base+"/profile").json()["language"]=="Kannada"
    profile.update(language="Hindi",name="Priya")
    assert client.patch(base+"/profile",json=profile).json()["name"]=="Priya"
    assert client.post(base+"/profile/avatar",content=b"bad",headers={"Content-Type":"image/png"}).status_code==422
    buf=BytesIO()
    Image.new("RGB",(10,10)).save(buf,"PNG")
    assert client.post(base+"/profile/avatar",content=buf.getvalue(),headers={"Content-Type":"image/png"}).json()["avatar"].startswith("data:image/jpeg")
    assert not client.get(base+"/profile",headers=_auth(demo)).json().get("avatar")
    assert post("/auth/password",dict(current="wrong",password="stronger pass")).status_code==403
    assert post("/auth/password",dict(current=creds["password"],password="stronger pass")).status_code==200
    assert client.get(base+"/me").status_code==401
    assert post("/auth/login",creds).status_code==401
    creds.update(password="stronger pass")
    client.headers.update(_auth(post("/auth/login",creds).json()["access_token"]))
    assert client.get(base+"/me").json()["merchant"]["language"]=="Hindi"
    assert post("/auth/logout",{}).status_code==200
    assert client.get(base+"/me").status_code==401
    assert post("/auth/google/start",{}).status_code==503
    from app.models.workspace import sessions
    client.headers.update(_auth(post("/auth/login",creds).json()["access_token"]))
    with client.app.state.session_factory() as db:
        db.execute(sessions.update().values(expires=utc_now()-timedelta(minutes=1)))
        db.commit()
    assert client.get(base+"/profile").status_code==401


def test_owner_commands(api_client):
    client,mid,_,token=api_client
    client.headers.update(_auth(token))
    base="/api/v1"
    def post(path,**data):
        return client.post(base+path,json=data)
    def dues():
        return client.get(base+"/dues").json()
    first=dues()[0]
    data=dict(invoice_id=first["id"],amount_paise=1,kind="reported",method="cash",reference="report1")
    def record():
        r=post("/payments/preview",**data)
        assert r.status_code==200,r.text
        url="/payments/"+r.json()["id"]+"/confirm"
        assert post(url,confirm=False).status_code==422
        assert post(url,confirm=True).json()["verified"] is False
        assert post(url,confirm=True).json()["duplicate"]
        assert post("/payments/preview",**data).status_code==409
    record()
    assert dues()[0]["due"]==first["due"]
    data.update(reference="manual1",kind="manual")
    stale=post("/payments/preview",**{**data,"reference":"stale1"}).json()["id"]
    record()
    assert post("/payments/"+stale+"/confirm",confirm=True).status_code==409
    assert dues()[0]["due"]==first["due"]-1
    with client.app.state.session_factory() as db:
        assert db.scalar(select(AuditLog).where(AuditLog.action=="payment.manual"))
        from app.models import Invoice
        from uuid import UUID
        with db.begin_nested():
            customer=db.get(Customer,db.get(Invoice,UUID(first["id"])).customer_id)
            customer.communication_consent=True
            customer.phone="9900000000"
        db.commit()
    when=(utc_now().astimezone(ZoneInfo("Asia/Kolkata"))+timedelta(days=2)).replace(hour=11)
    r=post("/reminders",invoice_id=first["id"],when=when.isoformat(),interval_days=3,limit=3,
           draft="Review your balance",language="Hindi",channel="phone")
    assert r.status_code==200,r.text
    uid=r.json()["id"]
    assert client.get(base+"/reminders").json()[0]["delivery"]=="Provider unavailable"
    assert post("/reminders",invoice_id=first["id"],when=when.isoformat(),interval_days=3,limit=3,
                draft="Review your balance",language="Hindi",channel="phone").status_code==409
    assert post("/reminders/simulate",response="ದಯವಿಟ್ಟು ಕರೆ ಮಾಡಬೇಡ").json()["stop"]
    assert post("/reminders/simulate",response="तीन दिन में").json()["proposed"]
    assert post("/reminders/"+uid+"/cancel").json()["status"]=="cancelled"
    assert post("/reminders/simulate",response="Main paanch din baad payment karunga").json()["proposed"]
