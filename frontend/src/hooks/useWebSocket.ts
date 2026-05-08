import { useEffect, useRef, useCallback } from 'react';
import type { WsEvent } from '../api/types';

// В dev: ws://localhost:8000/api/ws  (через vite proxy)
// В проде: ws(s)://<host>/api/ws    (через nginx)
function getWsUrl(): string {
  const proto = window.location.protocol === 'https:' ? 'wss' : 'ws';
  // В dev-режиме Vite сам проксирует ws:// на 8000
  return `${proto}://${window.location.host}/api/ws`;
}

interface UseWebSocketOptions {
  onMessage: (event: WsEvent) => void;
  enabled?: boolean;
}

export function useWebSocket({ onMessage, enabled = true }: UseWebSocketOptions) {
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const onMessageRef = useRef(onMessage);
  onMessageRef.current = onMessage;

  const connect = useCallback(() => {
    if (!enabled) return;

    const ws = new WebSocket(getWsUrl());
    wsRef.current = ws;

    ws.onmessage = (e) => {
      try {
        const event = JSON.parse(e.data) as WsEvent;
        onMessageRef.current(event);
      } catch {
        // ignore malformed messages
      }
    };

    ws.onclose = () => {
      // Переподключение через 3 секунды
      reconnectTimer.current = setTimeout(connect, 3000);
    };

    ws.onerror = () => {
      ws.close();
    };
  }, [enabled]);

  useEffect(() => {
    connect();
    return () => {
      wsRef.current?.close();
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
    };
  }, [connect]);
}
