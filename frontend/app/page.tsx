'use client';

import { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';


// export function formatLLMOutput(raw: string): string {
//   return raw
//     .replace(/\s+/g, ' ')
//     .replace(/\s([.,!?;:])/g, '$1')
//     .replace(/([.,!?;:])(?=\S)/g, '$1 ')
//     .replace(/\s'([a-z])/gi, "'$1")
//     .replace(/\b([A-Za-z])\s([A-Za-z]{1,2})\s([A-Za-z]{2,})\b/g, (_, a, b, c) => `${a}${b}${c}`)
//     .replace(/(\n\s*){2,}/g, '\n\n')
//     .trim();
// }

export function formatLLMOutput(raw: string): string {
  let text = raw
    .replace(/\r\n/g, '\n')
    .replace(/\t+/g, ' ')
    // Normalize spaces
    .replace(/\s{2,}/g, ' ')
    // Remove spaces before punctuation
    .replace(/\s+([.,!?;:])/g, '$1')
    // Ensure space after punctuation
    .replace(/([.,!?;:])(?!\s|$)/g, '$1 ')
    // Fix parentheses spacing
    .replace(/\s*\(\s*/g, ' (')
    .replace(/\s*\)\s*/g, ') ')
    // Fix contractions and possessives
    .replace(/'\s+/g, "'")
    // Add paragraph breaks after sentence ends
    .replace(/([.?!])\s+(?=[A-Z])/g, '$1\n\n')
    // Separate glued words from LLM artifacts (Losangeles → Los Angeles)
    .replace(/([a-z])([A-Z])/g, '$1 $2')
    // Preserve degree/unit formatting
    .replace(/(\d)(°[CF])/g, '$1 $2')
    // Add space before/after markdown pipes or slashes if missing
    .replace(/([^\s])([|/])([^\s])/g, '$1 $2 $3')
    .trim();

  // --- Markdown formatting rules ---
  // Turn "1. " or "- " lines into proper lists
  text = text.replace(/(?:^|\n)(\d+)\.\s+/g, '\n\n$1. ');
  text = text.replace(/(?:^|\n)([-*])\s+/g, '\n\n$1 ');

  // Convert common headings like "### section" or uppercase lines
  text = text.replace(/\n([A-Z][A-Z ]{3,})\n/g, (m, p1) => `\n### ${p1.trim().toLowerCase()}\n`);

  // Add code block wrappers for inline code patterns
  text = text.replace(/```+/g, '```'); // clean redundant fences
  text = text.replace(/(\s)([A-Za-z0-9_]+\([^)]*\))/g, '$1`$2`'); // function()
  text = text.replace(/([^\n])\n`/g, '$1\n\n`'); // ensure spacing before code

  // Clean up multiple newlines
  text = text.replace(/\n{3,}/g, '\n\n');

  return text.trim();
}

export default function ChatPage() {
  const [prompt, setPrompt] = useState('');
  const [response, setResponse] = useState('');
  const [loading, setLoading] = useState(false);
  const [apiKey, setApiKey] = useState('admin-1234');

  function handleClear() {
    setResponse('');
  }
  
  async function handleSend() {
    if (!prompt.trim()) return;
    setResponse('');
    setLoading(true);

    const res = await fetch(`${process.env.NEXT_PUBLIC_API_BASE}/v1/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-API-Key': apiKey,
      },
      body: JSON.stringify({
        prompt,
        stream: true,
      }),
    });

    if (!res.body) {
      setResponse('No response body (check backend streaming)');
      setLoading(false);
      return;
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      buffer = buffer.replace(/\r\n/g, '\n');

      let boundary;
      while ((boundary = buffer.indexOf('\n\n')) !== -1) {
        const rawEvent = buffer.slice(0, boundary);
        buffer = buffer.slice(boundary + 2);

        let eventType = 'message';
        let dataStr = '';

        for (const line of rawEvent.split('\n')) {
          if (line.startsWith('event:')) eventType = line.slice(6).trim();
          else if (line.startsWith('data:')) dataStr += line.slice(5).trim();
        }

        if (eventType === 'token') {
          setResponse(prev => formatLLMOutput(prev + dataStr));
          await new Promise(requestAnimationFrame);
        } else if (eventType === 'done') {
          // setResponse(prev => formatLLMOutput(prev));    
          setLoading(false);
        }
      }
    }

    setLoading(false);
    setPrompt('');
  }

  // useEffect(() => {
  //   messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  // }, [response]);

  return (
    <div style={{ fontFamily: 'sans-serif', backgroundColor: '#f9fafb', minHeight: '100vh' }}>
      <div style={{ maxWidth: '700px', margin: 'auto', padding: '2rem' }}>
        <h1 style={{ fontSize: '2rem', fontWeight: 'bold', marginBottom: '1.5rem' }}>PocketLLM Chat</h1>
      <div
        style={{
          backgroundColor: '#fff',
          borderRadius: '12px',
          boxShadow: '0 1px 3px rgba(0,0,0,0.1)',
          padding: '1rem',
          minHeight: '300px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'flex-end',
        }}
      >
          {/* <ReactMarkdown>{response || (loading ? 'Thinking…' : 'Ask me anything!')}</ReactMarkdown> */}
          <ReactMarkdown
            components={{
              p: ({ children }) => <p style={{ marginBottom: '1rem', lineHeight: '1.6' }}>{children}</p>,
              li: ({ children }) => <li style={{ marginLeft: '1.2rem' }}>{children}</li>,
              code: ({ children }) => (
                <code style={{ background: '#f3f4f6', padding: '0.2rem 0.4rem', borderRadius: '4px' }}>
                  {children}
                </code>
              ),
            }}
          >
            {response || (loading ? 'Thinking…' : 'Ask me anything!')}
          </ReactMarkdown>
        </div>

        <div style={{ display: 'flex', marginTop: '1rem' }}>
          <input
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Ask something..."
            style={{
              flex: 1,
              padding: '0.75rem 1rem',
              border: '1px solid #ddd',
              borderRadius: '10px',
              fontSize: '1rem',
              marginRight: '0.75rem',
            }}
            onKeyDown={(e) => e.key === 'Enter' && !loading && handleSend()}
          />
          <button
            onClick={handleSend}
            disabled={loading}
            style={{
              backgroundColor: loading ? '#ccc' : '#2563eb',
              color: 'white',
              border: 'none',
              borderRadius: '10px',
              padding: '0.75rem 1.25rem',
              cursor: loading ? 'default' : 'pointer',
              fontWeight: 500,
              fontSize: '1rem',
            }}
          >
            {loading ? 'Sending...' : 'Send'}
          </button>
          
          <button
            onClick={handleClear}
            disabled={!response || loading}
            title="Clear response"
            style={{
              backgroundColor: '#ef4444',
              color: 'white',
              border: 'none',
              borderRadius: '10px',
              padding: '0.75rem 1rem',
              cursor: !response || loading ? 'not-allowed' : 'pointer',
              fontWeight: 500,
              fontSize: '1rem',
            }}
          >
            Clear
          </button>
        </div>
      </div>
    </div>
  );
}