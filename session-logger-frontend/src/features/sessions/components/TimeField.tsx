import { Popover } from "radix-ui";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import WheelPicker from "@/components/ui/wheel-picker";

interface TimeFieldProps {
  id: string;
  label: string;
  /** The picker opens this far before now. */
  hoursAgo: number;
  /** 24-hour "HH:MM", or "" until picked. */
  value: string;
  onChange: (value: string) => void;
}

// The wheel's hour options run 0-11 and are labelled 1-12.
const toWheel = (time: string) => {
  const [hour, minute] = time.split(":").map(Number);
  return { hour: String((hour + 11) % 12), minute: String(minute), period: hour < 12 ? "am" : "pm" };
};

const fromWheel = ({ hour, minute, period }: Record<string, string>) => {
  const hour24 = ((Number(hour) + 1) % 12) + (period === "pm" ? 12 : 0);
  return `${String(hour24).padStart(2, "0")}:${minute.padStart(2, "0")}`;
};

const timeAgo = (hours: number) => new Date(Date.now() - hours * 3_600_000).toTimeString().slice(0, 5);

/** Time input that opens a wheel picker. */
export const TimeField = ({ id, label, hoursAgo, value, onChange }: TimeFieldProps) => {
  const wheel = value ? toWheel(value) : undefined;

  return (
    <div className="grid gap-1.5">
      <Label htmlFor={id}>{label}</Label>
      <Popover.Root onOpenChange={(open) => open && !value && onChange(timeAgo(hoursAgo))}>
        <Popover.Trigger asChild>
          <Button id={id} type="button" variant="outline">
            {wheel ? `${Number(wheel.hour) + 1}:${wheel.minute.padStart(2, "0")} ${wheel.period.toUpperCase()}` : "Select time"}
          </Button>
        </Popover.Trigger>
        <Popover.Portal>
          <Popover.Content sideOffset={4} className="z-50">
            {wheel && <WheelPicker label={label} value={wheel} onValueChange={(next) => onChange(fromWheel(next))} />}
          </Popover.Content>
        </Popover.Portal>
      </Popover.Root>
    </div>
  );
};
