import DatePicker from "react-datepicker";
import "react-datepicker/dist/react-datepicker.css";

interface Props {
  onChange: (selectedDate: Date | null) => void;
  selected: Date | null;
}

// Controlled by the parent so a form reset clears the picker.
const DateInput = ({ onChange, selected }: Props) => (
  <DatePicker onChange={onChange} selected={selected} />
);

export default DateInput;
