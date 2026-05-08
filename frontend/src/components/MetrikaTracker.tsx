import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';

export default function MetrikaTracker() {
  const location = useLocation();

  useEffect(() => {
    // ym() is injected in index.html
    const ym = (window as any).ym;
    if (ym) {
      ym(108325268, 'hit', window.location.href);
    }
  }, [location]);

  return null;
}
