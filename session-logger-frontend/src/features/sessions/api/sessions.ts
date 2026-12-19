import axios from "axios";
import { getAccessToken } from "@/lib/auth";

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
  const token = await getAccessToken();
  await axios.post("/api/sessions", session, { headers: token ? { Authorization: `Bearer ${token}` } : {} });
};
