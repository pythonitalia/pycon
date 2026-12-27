// Lambda Web Functions passes the listen address as one host:port value,
// while the standalone Next.js server reads HOSTNAME and PORT.
const address = process.env.AWS_LAMBDA_HTTP_ENDPOINT ?? "0.0.0.0:3000";
const separator = address.lastIndexOf(":");

process.env.HOSTNAME = address.slice(0, separator);
process.env.PORT = address.slice(separator + 1);

require("./server.js");
