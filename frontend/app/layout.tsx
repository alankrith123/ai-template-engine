import "./globals.css";
import type { Metadata, Viewport } from "next";
import { Inter } from "next/font/google";
import { AppHeader } from "@/components/app-header";
import { Providers } from "@/components/providers";
import { themeScript } from "@/components/theme";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter", display: "swap" });

export const metadata: Metadata = {
  title: { default: "AI Template Engine", template: "%s · AI Template Engine" },
  description: "Turn your documents into cited reports and slide decks.",
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#f8fafc" },
    { media: "(prefers-color-scheme: dark)", color: "#0b0f19" },
  ],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={inter.variable} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body className="min-h-screen font-sans">
        <Providers>
          <AppHeader
            nav={[
              { href: "/upload", label: "Upload" },
              { href: "/chat", label: "Outline" },
              { href: "/preview", label: "Preview" },
            ]}
          />
          <main>{children}</main>
        </Providers>
      </body>
    </html>
  );
}
