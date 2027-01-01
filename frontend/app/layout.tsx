import type { Metadata, Viewport } from "next";
import "@fontsource-variable/heebo";
import "@fontsource-variable/frank-ruhl-libre";
import "./globals.css";

import { ThemeProvider } from "@/context/ThemeContext";
import { CurrencyProvider } from "@/context/CurrencyContext";
import { AuthProvider } from "@/context/AuthContext";
import { LocaleProvider } from "@/context/LocaleContext";

const THEME_INIT_SCRIPT = `(function(){try{var k="wanderlust-theme";var t=localStorage.getItem(k)||"light";var d=t==="dark"||(t==="system"&&window.matchMedia&&window.matchMedia("(prefers-color-scheme: dark)").matches);var r=document.documentElement;if(d){r.classList.add("dark");r.style.colorScheme="dark";}else{r.classList.remove("dark");r.style.colorScheme="light";}}catch(e){}})();`;

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 5,
  viewportFit: "cover",
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#FAF8F5" },
    { media: "(prefers-color-scheme: dark)", color: "#0B0F17" },
  ],
};

export const metadata: Metadata = {
  title: "AgentTravelPlanner | תכנון חופשות ומסעות בהתאמה אישית",
  description:
    "גלו יעדים עוצרי נשימה ותכננו את החופשה המושלמת בעזרת 36+ מומחי טיולים חכמים מבוססי AI: טיסות, מלונות, כשרות, תקציב ומסלולים.",
  manifest: "/manifest.json",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="he" dir="rtl" className="scroll-smooth" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body className="antialiased bg-canvas text-ink font-sans selection:bg-brand-soft selection:text-brand min-h-[100dvh] text-start transition-colors duration-200">
        <ThemeProvider>
          <AuthProvider>
            <LocaleProvider>
              <CurrencyProvider>
                {children}
              </CurrencyProvider>
            </LocaleProvider>
          </AuthProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
