import path from "node:path";
import {fileURLToPath} from "node:url";
const config = {
  outputFileTracingRoot: path.dirname(fileURLToPath(import.meta.url)),
  async rewrites() {
    return [{source: "/api/:path*", destination: `${process.env.API_URL || "http://api:8000"}/:path*`}]
  }
};
export default config;
