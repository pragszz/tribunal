// The free host stops an unused app after 15 minutes, which deletes its trials.
// While a finished trial is open, this keeps the app running for up to 2 hours.
const EVERY = 5 * 60 * 1000;
const UNTIL = Date.now() + 2 * 60 * 60 * 1000;

const timer = setInterval(() => {
  if (Date.now() > UNTIL) clearInterval(timer);
  else fetch("/health", { cache: "no-store" }).catch(() => {});
}, EVERY);
