'use client';

import { useEffect, useState } from 'react';

export default function DevPage() {
  const [apiKey, setApiKey] = useState(process.env.NEXT_PUBLIC_DEFAULT_API_KEY || '');
  const [metrics, setMetrics] = useState<any>({});
  const base = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8788';

  async function fetchMetrics() {
    const res = await fetch(`${base}/v1/metrics`, { headers: { 'X-API-Key': apiKey } });
    const j = await res.json();
    setMetrics(j);
  }

  return (
    <main>
      <h2>Developer Portal</h2>
      <div style={{display:'flex', gap:8}}>
        <input placeholder="X-API-Key (viewer or admin)" value={apiKey} onChange={e=>setApiKey(e.target.value)} style={{flex:1}}/>
        <button onClick={fetchMetrics}>Get Metrics</button>
      </div>
      <pre style={{border:'1px solid #ddd', padding:12, marginTop:8}}>{JSON.stringify(metrics, null, 2)}</pre>
    </main>
  );
}