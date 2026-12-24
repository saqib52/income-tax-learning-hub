import type { Metadata } from "next";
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

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`${inter.variable} ${notoUrdu.variable}`}>
      <body className="flex min-h-screen font-sans antialiased">
        <AuthGate>
          <PackProvider>
            <Sidebar />
            <main className="flex-1 overflow-y-auto px-8 py-8">
              <div className="mx-auto max-w-5xl">{children}</div>
            </main>
          </PackProvider>
        </AuthGate>
      </body>
    </html>
  );
}
