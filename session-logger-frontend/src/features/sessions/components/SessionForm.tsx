import { useEffect, useState, type ComponentProps } from "react";
import axios from "axios";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { createSession, getLocations, type Location } from "../api/sessions";
import { StarRating } from "./StarRating";
import { TimeField } from "./TimeField";

interface FormState {
  locationId: string;
  date: string;
  timeIn: string;
  timeOut: string;
  rating: number | null;
}

const EMPTY: FormState = { locationId: "", date: "", timeIn: "", timeOut: "", rating: null };

export const SessionForm = () => {
  const [locations, setLocations] = useState<Location[]>([]);
  const [form, setForm] = useState<FormState>(EMPTY);
  const [saving, setSaving] = useState(false);
  const [locationsFailed, setLocationsFailed] = useState(false);

  useEffect(() => {
    getLocations()
      .then(setLocations)
      .catch((error: unknown) => {
        console.error(error);
        setLocationsFailed(true);
      });
  }, []);

  const update = (change: Partial<FormState>) => setForm((prev) => ({ ...prev, ...change }));

  const handleSubmit: ComponentProps<"form">["onSubmit"] = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await createSession({
        location_id: Number(form.locationId),
        date: form.date,
        time_in: form.timeIn,
        time_out: form.timeOut,
        rating: form.rating,
      });
      setForm(EMPTY);
      alert("Session logged!");
    } catch (error) {
      const detail: unknown = axios.isAxiosError(error) && error.response?.data?.detail;
      alert(detail ? JSON.stringify(detail) : "Something went wrong. Try again please.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card className="w-full max-w-md">
      <CardHeader>
        <CardTitle>Log a session</CardTitle>
        <CardDescription>We'll add the buoy and tide readings.</CardDescription>
      </CardHeader>
      <form onSubmit={handleSubmit}>
        <CardContent className="grid gap-4">
          <div className="grid gap-1.5">
            <Label htmlFor="spot">Where'd ya surf?</Label>
            <Select
              required
              value={form.locationId}
              onValueChange={(locationId) => update({ locationId })}
            >
              <SelectTrigger id="spot" className="w-full">
                <SelectValue placeholder="Select a spot" />
              </SelectTrigger>
              <SelectContent position="popper">
                {locations.map(({ id, spot_name }) => (
                  <SelectItem key={id} value={String(id)}>
                    {spot_name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {locationsFailed && (
              <p role="alert" className="text-sm text-destructive">
                Couldn't load spots. Refresh to try again.
              </p>
            )}
          </div>
          <div className="grid gap-1.5">
            <Label htmlFor="date">What day did you surf?</Label>
            <Input
              id="date"
              type="date"
              required
              value={form.date}
              onChange={(e) => update({ date: e.target.value })}
            />
          </div>
          <TimeField
            id="time-in"
            label="What time did you get in?"
            hoursAgo={2}
            value={form.timeIn}
            onChange={(timeIn) => update({ timeIn })}
          />
          <TimeField
            id="time-out"
            label="What time did you get out?"
            hoursAgo={0}
            value={form.timeOut}
            onChange={(timeOut) => update({ timeOut })}
          />
          <fieldset className="grid gap-1.5">
            <legend className="mb-1.5 text-sm leading-none font-medium">
              How would you rate your session?
            </legend>
            <StarRating value={form.rating} onChange={(rating) => update({ rating })} />
          </fieldset>
        </CardContent>
        <CardFooter>
          <Button type="submit" className="w-full" disabled={saving || !form.timeIn || !form.timeOut}>
            {saving ? "Saving..." : "Submit"}
          </Button>
        </CardFooter>
      </form>
    </Card>
  );
};
