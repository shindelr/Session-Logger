import { useRef, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { LOGIN_PATH } from "@/config/paths";
import { supabase } from "@/lib/supabase/client";

const fields = [
  { name: "password", label: "Password" },
  { name: "confirm", label: "Confirm password" },
];

const CreateAccount = () => {
  const [params] = useSearchParams();
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  // The invite token works once, so a retry must not spend it again.
  const verified = useRef(false);
  const recovery = params.get("type") === "recovery";
  const title = recovery ? "Change password" : "Create account";

  const createAccount = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const password = String(form.get("password"));
    if (password !== form.get("confirm")) return setError("Passwords do not match");
    setIsLoading(true);
    setError(null);

    try {
      if (!verified.current) {
        const { error } = await supabase.auth.verifyOtp({ token_hash: params.get("token_hash") ?? "", type: recovery ? "recovery" : "invite" });
        if (error) throw error;
        verified.current = true;
      }
      const { error } = await supabase.auth.updateUser({ password });
      if (error) throw error;
      await supabase.auth.signOut();
      alert(`${recovery ? "Password changed" : "Account created"}. Sign in to continue.`);
      location.href = LOGIN_PATH;
    } catch (error: unknown) {
      setError(error instanceof Error ? error.message : "An error occurred");
      setIsLoading(false);
    }
  };

  return (
    <main className="flex justify-center p-4 sm:py-10">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle className="font-medium text-lg tracking-normal">{title}</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={createAccount} className="flex flex-col gap-6">
            {fields.map(({ name, label }) => (
              <div key={name} className="grid gap-2">
                <Label htmlFor={name}>{label}</Label>
                <Input id={name} name={name} type="password" autoComplete="new-password" minLength={6} required />
              </div>
            ))}
            {error && <p className="text-sm text-red-500">{error}</p>}
            <Button type="submit" className="w-full" disabled={isLoading}>
              {title}
            </Button>
          </form>
        </CardContent>
      </Card>
    </main>
  );
};

export default CreateAccount;
