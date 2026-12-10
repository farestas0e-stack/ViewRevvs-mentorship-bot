import json
from pathlib import Path
from dataclasses import dataclass

@dataclass
class Settings:
    server_a_id:int; server_b_id:int; first_role:int; renewal_role:int; access_role:int; staff_role:int
    first_link:str; renewal_link:str; duration_days:int; grace_days:int; invite_hours:int; db_path:str

def load_settings():
    p=Path("config/config.json")
    if not p.exists(): raise RuntimeError("Copy config/config.example.json to config/config.json and fill it in.")
    d=json.loads(p.read_text()); r=d["roles"]; m=d.get("membership",{}); l=d["purchase_links"]
    def ident(v,n):
        try: x=int(v); assert x>0; return x
        except Exception: raise RuntimeError(f"Invalid numeric config value: {n}")
    for k in ("first_purchase","renewal"):
        if not str(l.get(k,"")).startswith(("https://","http://")): raise RuntimeError(f"Set purchase_links.{k}")
    return Settings(ident(d.get("server_a_id"),"server_a_id"),ident(d.get("server_b_id"),"server_b_id"),
      ident(r.get("first_purchase"),"roles.first_purchase"),ident(r.get("renewal"),"roles.renewal"),
      ident(r.get("mentorship_access_server_b"),"roles.mentorship_access_server_b"),ident(r.get("staff_server_a"),"roles.staff_server_a"),
      l["first_purchase"],l["renewal"],30,int(m.get("grace_period_days",3)),int(m.get("invite_expiry_hours",24)),
      d.get("database_path","data/mentorship.sqlite3"))
