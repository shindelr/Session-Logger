import axios from "axios";

export interface Location {
  id: number;
  spot_name: string;
}

// Date and times are local to the spot.
export interface SessionCreate {
  location_id: number;
  date: string;
  time_in: string;
  time_out: string;
  rating: number | null;
}

export const getLocations = async (): Promise<Location[]> =>
  (await axios.get<Location[]>("/api/locations")).data;

export const createSession = async (session: SessionCreate): Promise<void> => {
  await axios.post("/api/sessions", session);
};
