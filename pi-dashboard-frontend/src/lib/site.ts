/** What differs between the sites in the components they share. */
export const site = {
  name: "Pi Dashboard",
  description:
    "System metrics, Docker containers and notes for a Raspberry Pi.",
  /** Shown in the footer, as if the server was started in a terminal. */
  prompt: "pi@dashboard:~$",
  command: "uv run pi-dashboard",
  /** The first page is the one that "/" opens. */
  navItems: [
    { name: "Dashboard", href: "/dashboard" },
    { name: "System", href: "/system" },
    { name: "Notes", href: "/notes" },
  ],
};
