// Renders the header bar. Holds a page title.

import { ReactNode } from "react";

interface Props {
  children: ReactNode;
}

function Header({ children }: Props) {
  return (
    <div className="header">
      <h1 className="px-4 py-2 text-3xl font-medium">{children}</h1>
    </div>
  );
}

export default Header;
