import { Component, type ReactNode } from "react";
import { ErrorNotice } from "../components/States";

interface ErrorBoundaryState {
  error: Error | null;
}

/** Shows what went wrong when a screen fails to draw, instead of a blank page. */
export class ErrorBoundary extends Component<{ children: ReactNode }, ErrorBoundaryState> {
  override state: ErrorBoundaryState = { error: null };

  static getDerivedStateFromError(error: unknown): ErrorBoundaryState {
    return { error: error instanceof Error ? error : new Error(String(error)) };
  }

  override render() {
    if (this.state.error !== null) {
      return (
        <ErrorNotice
          title="This screen hit a problem"
          error={this.state.error}
          onRetry={() => {
            this.setState({ error: null });
          }}
        />
      );
    }
    return this.props.children;
  }
}
