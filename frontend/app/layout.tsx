export const metadata = { title: 'PocketLLM Portal', description: 'Framework-agnostic UI for PocketLLM' }
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{fontFamily:'system-ui, Arial, sans-serif', padding: 20}}>
        <h1 style={{marginBottom: 10}}>PocketLLM Portal</h1>
        <nav style={{display:'flex', gap:12, marginBottom: 20}}>
          <a href="/">Chat</a>
          <a href="/developer">Developer</a>
          <a href="/admin">Admin</a>
        </nav>
        {children}
      </body>
    </html>
  );
}