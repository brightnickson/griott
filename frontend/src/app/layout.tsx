import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'GRIOT - Lead Generation & Web Intelligence',
  description: 'Internal Lead Generation and Web Intelligence Platform',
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
