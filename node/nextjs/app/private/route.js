export function GET() {
  return Response.json({ message: "Sign in first" }, { status: 401 });
}
