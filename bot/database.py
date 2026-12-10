import aiosqlite
from pathlib import Path

class Database:
    def __init__(self,path): self.path=path; self.conn=None
    async def open(self):
        Path(self.path).parent.mkdir(parents=True,exist_ok=True)
        self.conn=await aiosqlite.connect(self.path); self.conn.row_factory=aiosqlite.Row
        await self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY,user_id INTEGER,guild_id INTEGER,channel_id INTEGER UNIQUE,email TEXT,whop_username TEXT,purchase_type TEXT,status TEXT DEFAULT 'open',created_at INTEGER);
        CREATE TABLE IF NOT EXISTS memberships(user_id INTEGER PRIMARY KEY,started_at INTEGER,expires_at INTEGER,grace_until INTEGER,status TEXT,last_type TEXT,updated_at INTEGER);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);
        """); await self.conn.commit()
    async def close(self):
        if self.conn: await self.conn.close()
    async def execute(self,sql,args=()):
        await self.conn.execute(sql,args); await self.conn.commit()
    async def one(self,sql,args=()):
        async with self.conn.execute(sql,args) as c: return await c.fetchone()
    async def all(self,sql,args=()):
        async with self.conn.execute(sql,args) as c: return await c.fetchall()
    async def setting(self,k):
        r=await self.one("SELECT value FROM settings WHERE key=?",(k,)); return r["value"] if r else None
    async def set_setting(self,k,v):
        await self.execute("INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(k,str(v)))
