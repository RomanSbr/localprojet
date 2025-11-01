export type SessionEvent =
  | {
      type: "message" | "history" | "job";
      payload: {
        id: string;
        role?: string;
        content?: string;
        created_at?: string;
        finish_reason?: string | null;
        status?: string;
        command?: string[] | string;
        stdout?: string | null;
        stderr?: string | null;
        exit_code?: number | null;
        finished_at?: string | null;
        started_at?: string | null;
      };
    }
  | {
      type: "status";
      payload: Record<string, unknown>;
    };

export class SessionWebSocket {
  private socket: WebSocket | null = null;

  connect(sessionId: string, handler: (event: SessionEvent) => void) {
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    this.socket = new WebSocket(`${protocol}://${window.location.host}/ws/sessions/${sessionId}`);
    this.socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data) as SessionEvent;
        handler(data);
      } catch (err) {
        console.error("Failed to parse websocket event", err);
      }
    };
    this.socket.onclose = () => {
      this.socket = null;
    };
  }

  disconnect() {
    this.socket?.close(1000, "client-disconnect");
    this.socket = null;
  }
}
