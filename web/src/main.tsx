import { MutationCache, QueryCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { ApiError } from "./api/client";
import { queryKeys } from "./api/queries";
import { App } from "./app/App";
import "./index.css";

/** Any request the server refuses for want of a session sends the remote back to the sign-in screen. */
function signOutWhenUnauthorized(error: Error) {
  if (error instanceof ApiError && error.isUnauthorized) {
    queryClient.setQueryData(queryKeys.session, false);
  }
}

const queryClient = new QueryClient({
  queryCache: new QueryCache({ onError: signOutWhenUnauthorized }),
  mutationCache: new MutationCache({ onError: signOutWhenUnauthorized }),
  defaultOptions: {
    queries: {
      // The server refusing a request (a 4xx) won't change on a retry; a dropped connection might.
      retry: (failureCount, error) => !(error instanceof ApiError && error.status < 500) && failureCount < 2,
    },
  },
});

const root = document.getElementById("root");
if (root === null) {
  throw new Error("index.html has no #root element to render into.");
}

createRoot(root).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </StrictMode>,
);
