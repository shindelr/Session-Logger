// The input form for the spot surfed at and the time surfed. Should be a form
// containing a dropdown for surf spots, two input fields for time, a star rating,
// and a submit button.

import SelectMenu from "./SelectMenu";
import TimeInput from "./TimeInput";
import StarRater from "./StarRater";
import SubmitButton from "./SubmitButton";
import { useEffect, useState } from "react";
import axios from "axios";
import DateInput from "./DateInput";

interface Location {
  id: number;
  spot_name: string;
}

// Local YYYY-MM-DD. toISOString would shift evening dates to the next UTC day.
const toLocalDate = (d: Date): string =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

const InputForm = () => {
  const [locations, setLocations] = useState<Location[]>([]);
  //   State fields for the form
  const [spot, setSpot] = useState("");
  const [timeIn, setTimeIn] = useState("");
  const [timeOut, setTimeOut] = useState("");
  const [rating, setRating] = useState<null | number>(null);
  const [loadBool, setLoadBool] = useState(false);
  const [date, setDate] = useState<Date | null>(null);

  useEffect(() => {
    axios.get<Location[]>("/api/locations").then((res) => setLocations(res.data));
  }, []);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setLoadBool(true);

    // Store form data
    const formData = {
      location_id: locations.find((l) => l.spot_name === spot)?.id,
      date: date && toLocalDate(date),
      time_in: timeIn,
      time_out: timeOut,
      rating,
    };

    // Check to make sure the data was saved
    console.log(formData);

    // Try to post the data to the backend
    try {
      const response = await axios.post("/api/sessions", formData);
      console.log(response.data);
      setLoadBool(false);
      alert("Session logged!");
    } catch (error) {
        if (axios.isAxiosError(error) && error.response) {
          alert(JSON.stringify(error.response.data.detail));
          console.log("Error: " + error);
          setLoadBool(false);
        }
        else {
          console.log("Error: " + error);
          alert("Something went wrong. Try again please.");
          setLoadBool(false);
        }
    }

    // Reset State Values
    setSpot("");
    setTimeIn("");
    setTimeOut("");
    setDate(null);
    setRating(null);
  };

  return (
    <form onSubmit={handleSubmit}>
      <div className="mb-3">

        <div id="spot-select-container">
          <label className="form-label"> Where'd ya surf?</label>
          <SelectMenu
            itemsArray={locations.map((l) => l.spot_name)}
            value={spot}
            onChange={(selectedSpot: string) => {
              setSpot(selectedSpot);
              console.log(selectedSpot);
            }}
          />
        </div>

        <div id="date-input-container">
          <label className="form-label"> What day did you surf?</label>
          <DateInput
            onChange={setDate}
            selected={date}
          />
        </div>

        <div id="time-in-container">
          <label className="form-label"> What time did you get in?</label>
          <TimeInput
            value={timeIn}
            onChange={(selectedTime: string) => {
              setTimeIn(selectedTime);
            }}
          />
        </div>

        <div id="time-out-container">
          <label className="form-label"> What time did you get out?</label>
          <TimeInput
            value={timeOut}
            onChange={(selectedTime: string) => {
              setTimeOut(selectedTime);
            }}
          />
        </div>

        <div id="sesh-rating-container">
          <label className="form-label">How would you rate your session?</label>
          <StarRater
            value={rating}
            onChange={(selectedStars: number | null) => {
              setRating(selectedStars);
            }}
          />
        </div>

        <div id="submit-btn-container">
          <SubmitButton
            buttonType="primary"
            label="Submit"
            loadBool={loadBool}
            onClick={() => {
              handleSubmit;
            }}
          />
        </div>
      </div>
    </form>
  );
};

export default InputForm;
