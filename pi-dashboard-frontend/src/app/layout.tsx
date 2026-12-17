import type { Metadata } from "next";

import "./globals.css";
import Footer from "@/components/Footer";
import HostName from "@/components/HostName";
import Navigation from "@/components/Navigation";
import { SystemProvider } from "@/contexts/SystemContext";
import { site } from "@/lib/site";

export const metadata: Metadata = {
  title: site.name,
  description: site.description,
  keywords: ["fastapi", "python", "raspberry pi", "dashboard", "monitoring"],
  formatDetection: {
    email: false,
    address: false,
    telephone: false,
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>
        <SystemProvider>
          <div className="h-screen flex flex-col bg-background">
            <Navigation titleSuffix={<HostName />} />
            <main className="flex-1 overflow-hidden px-4 pt-4 pb-16">
              {children}
            </main>
            <Footer />
          </div>
        </SystemProvider>
      </body>
    </html>
  );
}
