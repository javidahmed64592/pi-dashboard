"use client";

import { useSystem } from "@/contexts/SystemContext";

/** The Pi's name, shown after the site's name once it's known. */
const HostName = () => {
  const { systemInfo } = useSystem();
  if (!systemInfo) return null;

  return <span className="text-neon-green"> - {systemInfo.hostname}</span>;
};

export default HostName;
