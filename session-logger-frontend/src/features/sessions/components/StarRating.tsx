import { Star } from "lucide-react";
import { cn } from "@/lib/utils";

interface Props {
  value: number | null;
  onChange: (rating: number) => void;
}

export const StarRating = ({ value, onChange }: Props) => (
  <div className="flex">
    {[1, 2, 3, 4, 5].map((stars) => (
      <div
        key={stars}
        className="relative rounded-md p-1 has-focus-visible:ring-3 has-focus-visible:ring-ring/50"
      >
        <input
          type="radio"
          name="rating"
          className="absolute inset-0 cursor-pointer opacity-0"
          aria-label={stars === 1 ? "1 star" : `${stars} stars`}
          checked={value === stars}
          onChange={() => onChange(stars)}
        />
        <Star
          className={cn(
            "size-7 text-muted-foreground",
            value !== null && stars <= value && "fill-amber-400 text-amber-400",
          )}
        />
      </div>
    ))}
  </div>
);
