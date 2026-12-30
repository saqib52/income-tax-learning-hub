import type { Metadata, Viewport } from "next";
import { Inter, Noto_Naskh_Arabic } from "next/font/google";
import "./globals.css";
import { AuthGate } from "@/components/AuthGate";
import { PackProvider } from "@/components/PackContext";
import { Sidebar } from "@/components/Sidebar";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const notoUrdu = Noto_Naskh_Arabic({
  subsets: ["arabic"],
  weight: ["400", "600", "700"],
  variable: "--font-urdu",
});

export const metadata: Metadata = {
  title: "Pakistan Income Tax Learning Lab",
  description: "AI-powered educational platform for Pakistan Income Tax Law",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`${inter.variable} ${notoUrdu.variable}`}>
      <body className="flex min-h-screen flex-col overflow-x-hidden font-sans antialiased lg:flex-row">
        <AuthGate>
          <PackProvider>
            <Sidebar />
            <main className="min-w-0 flex-1 overflow-y-auto px-4 py-5 sm:px-6 sm:py-6 lg:px-8 lg:py-8">
              <div className="mx-auto max-w-5xl">{children}</div>
            </main>
          </PackProvider>
        </AuthGate>
      </body>
    </html>
  );
}
