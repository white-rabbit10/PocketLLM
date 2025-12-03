'use client';

import { useState } from 'react';

export default function AdminPage() {
  const [apiKey, setApiKey] = useState(process.env.NEXT_PUBLIC_DEFAULT_API_KEY || '');
  const [envInfo, setEnvInfo] = useState<any>({});
  const [prefix, setPrefix] = useState('');
  const base = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8788';

  async function getEnv() {
    const res = await fetch(`${base}/v1/admin/env`, { headers: { 'X-API-Key': apiKey } });
    setEnvInfo(await res.json());
  }
  async function evict() {
    const qs = new URLSearchParams(prefix ? { prefix } : {}).toString();
    await fetch(`${base}/v1/cache?${qs}`, { method:'DELETE', headers: { 'X-API-Key': apiKey } });
    alert('Eviction requested');
  }
  async function prewarm() {
    await fetch(`${base}/v1/cache/prewarm`, {
      method: 'POST',
      headers: { 'Content-Type':'application/json', 'X-API-Key': apiKey },
      body: JSON.stringify({ templates: [{ prompt: 'Hello TinyLlama!' }] })
    });
    alert('Prewarm started');
  }

  return (
    <main>
      <h2>Admin Console</h2>
      <div style={{display:'flex', gap:8, marginBottom:8}}>
        <input placeholder="X-API-Key (admin)" value={apiKey} onChange={e=>setApiKey(e.target.value)} style={{flex:1}}/>
        <button onClick={getEnv}>Env</button>
      </div>
      <pre style={{border:'1px solid #ddd', padding:12}}>{JSON.stringify(envInfo, null, 2)}</pre>

      <h3>Cache</h3>
      <div style={{display:'flex', gap:8}}>
        <input placeholder="prefix" value={prefix} onChange={e=>setPrefix(e.target.value)}/>
        <button onClick={evict}>Evict</button>
        <button onClick={prewarm}>Pre-warm</button>
      </div>
    </main>
  );
}