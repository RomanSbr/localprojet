import axios from "axios";

const client = axios.create({
  baseURL: "/api",
  timeout: 60000
});

client.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      console.error("API error", error.response);
    } else {
      console.error("Network error", error);
    }
    return Promise.reject(error);
  }
);

export default client;
