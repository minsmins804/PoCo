import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'PoCo Web Agent',
  description: 'Agentic PoC Exploit Generation for Smart Contracts',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
