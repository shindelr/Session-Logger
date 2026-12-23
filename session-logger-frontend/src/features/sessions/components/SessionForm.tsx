import { useEffect, useState, type ComponentProps } from "react";
import axios from "axios";
import { format, parse } from "date-fns";
import { Popover } from "radix-ui";
import { Button } from "@/components/ui/button";
import { Calendar } from "@/components/ui/calendar";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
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
  /** Once true, get in stops moving get out. */
  timeOutEdited: boolean;
  rating: number | null;
}

const emptyForm = (): FormState => ({
  locationId: "",
  date: format(new Date(), "yyyy-MM-dd"),
  timeIn: "",
  timeOut: "",
  timeOutEdited: false,
  rating: null,
});

const twoHoursAfter = (time: string) =>
  `${String((Number(time.slice(0, 2)) + 2) % 24).padStart(2, "0")}${time.slice(2)}`;

export const SessionForm = () => {
  const [locations, setLocations] = useState<Location[]>([]);
  const [form, setForm] = useState<FormState>(emptyForm);
  const [saving, setSaving] = useState(false);
  const [dateOpen, setDateOpen] = useState(false);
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

  const setTimeIn = (timeIn: string) =>
    setForm((prev) => ({ ...prev, timeIn, timeOut: prev.timeOutEdited ? prev.timeOut : twoHoursAfter(timeIn) }));

  // Filling an empty get out on open is still the default, not an edit.
  const setTimeOut = (timeOut: string) =>
    setForm((prev) => ({ ...prev, timeOut, timeOutEdited: prev.timeOut !== "" }));

  const date = parse(form.date, "yyyy-MM-dd", new Date());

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
      setForm(emptyForm());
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
            <Popover.Root open={dateOpen} onOpenChange={setDateOpen}>
              <Popover.Trigger asChild>
                <Button id="date" type="button" variant="outline">
                  {format(date, "PPP")}
                </Button>
              </Popover.Trigger>
              <Popover.Portal>
                <Popover.Content sideOffset={4} className="z-50 rounded-lg border shadow-md">
                  <Calendar
                    mode="single"
                    required
                    selected={date}
                    defaultMonth={date}
                    onSelect={(day) => {
                      update({ date: format(day, "yyyy-MM-dd") });
                      setDateOpen(false);
                    }}
                  />
                </Popover.Content>
              </Popover.Portal>
            </Popover.Root>
          </div>
          <TimeField
            id="time-in"
            label="What time did you get in?"
            hoursAgo={2}
            value={form.timeIn}
            onChange={setTimeIn}
          />
          <TimeField
            id="time-out"
            label="What time did you get out?"
            hoursAgo={0}
            value={form.timeOut}
            onChange={setTimeOut}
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
