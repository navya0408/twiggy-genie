const PATHS = {
  chat: "M4 5h16v11H9l-5 4z", bag: "M6 8h12l1 12H5zM9 8a3 3 0 0 1 6 0", user: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21c1-4 4-6 8-6s7 2 8 6",
  mic: "M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM5 11a7 7 0 0 0 14 0M12 18v3",
  sound: "M4 9v6h4l5 4V5L8 9zM16.5 8.5a5 5 0 0 1 0 7", mute: "M4 9v6h4l5 4V5L8 9zM17 9.5l5 5M22 9.5l-5 5",
  send: "M3 11l18-8-8 18-2-8z", copy: "M9 9h11v11H9zM5 15H4V4h11v1", tick: "M5 12l5 5 9-10",
  flame: "M12 3c1 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-4 3-6 1 2 2 2 3 2 0-3-1-5 0-7z", leaf: "M5 19C5 9 11 5 20 4c0 10-5 15-13 14M5 20l8-8",
  shield: "M12 3l8 3v5c0 5-3.500 8-8 10-4.500-2-8-5-8-10V6zM8.500 12l2.500 2.500 4.500-5", eye: "M2 12s3.500-7 10-7 10 7 10 7-3.500 7-10 7-10-7-10-7zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
  bowl: "M3 11h18a9 9 0 0 1-18 0zM8 7V4M12 7V4M16 7V4", bolt: "M13 2L4 14h7l-1 8 9-12h-7z",
};
export default ({ name, size = 20 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={PATHS[name]} /></svg>
);
