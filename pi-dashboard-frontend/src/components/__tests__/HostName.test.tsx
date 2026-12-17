import { render, screen } from "@testing-library/react";

import HostName from "@/components/HostName";
import { useSystem } from "@/contexts/SystemContext";

jest.mock("../../contexts/SystemContext", () => ({ useSystem: jest.fn() }));

const mockUseSystem = useSystem as jest.Mock;

describe("HostName", () => {
  it("shows the name of the Pi", () => {
    mockUseSystem.mockReturnValue({ systemInfo: { hostname: "raspberrypi" } });
    render(<HostName />);
    expect(screen.getByText("- raspberrypi")).toBeInTheDocument();
  });

  it("shows nothing until the name is known", () => {
    mockUseSystem.mockReturnValue({ systemInfo: null });
    const { container } = render(<HostName />);
    expect(container).toBeEmptyDOMElement();
  });
});
