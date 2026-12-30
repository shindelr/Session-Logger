// Renders the header bar. Holds a page title and, when signed in, a sign out button.

import { ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { signOut, useSession } from "@/lib/auth";

interface Props {
  children: ReactNode;
}

function Header({ children }: Props) {
  const session = useSession();
  return (
    <div className="header flex items-center justify-between px-4 py-2">
      <h1 className="text-3xl font-medium">{children}</h1>
      {session && (
        <Button variant="ghost" onClick={signOut}>
          Sign out
        </Button>
      )}
    </div>
  );
}

export default Header;
