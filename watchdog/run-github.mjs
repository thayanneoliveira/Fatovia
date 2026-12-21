import {supervise} from "./src/index.mjs";

const result = await supervise({
  GITHUB_TOKEN: process.env.GH_TOKEN,
  WATCHDOG_MODE: "active"
}, new Date(), {repositoryGate: process.env.IG_PUBLISH_ENABLED ?? "false"});
console.log(JSON.stringify(result));
if (result.action === "attention") process.exitCode = 1;
