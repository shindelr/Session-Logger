import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { supabase } from "@/lib/supabase/client";

const ForgotPassword = () => {
  const [message, setMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [sent, setSent] = useState(false);

  const sendLink = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setIsLoading(true);
    const email = String(new FormData(e.currentTarget).get("email"));
    const { error } = await supabase.auth.resetPasswordForEmail(email);
    setMessage(error ? error.message : "Check your email for a reset link.");
    setSent(!error); // one email per page load
    setIsLoading(false);
  };

  return (
    <main className="flex justify-center p-4 sm:py-10">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle className="font-medium text-lg tracking-normal">Forgot password</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={sendLink} className="flex flex-col gap-6">
            <div className="grid gap-2">
              <Label htmlFor="email">Email</Label>
              <Input id="email" name="email" type="email" required />
            </div>
            {message && <p role="status" className="text-sm">{message}</p>}
            <Button type="submit" className="w-full" disabled={isLoading || sent}>
              Send reset link
            </Button>
          </form>
        </CardContent>
      </Card>
    </main>
  );
};

export default ForgotPassword;
