import createClient from "openapi-fetch";
import type { components, paths } from "./schema";

/** The typed client for the server's API, generated from its OpenAPI document by `npm run api`. */
export const api = createClient<paths>();

type Schemas = components["schemas"];
export type Effect = Schemas["EffectInfo"];
export type Palette = Schemas["PaletteInfo"];
export type Preset = Schemas["PresetInfo"];
export type Scene = Schemas["Scene"];
export type StripState = Schemas["StripState"];
export type Schedule = Schemas["Schedule"];
export type ScheduleInput = Schemas["ScheduleInput"];
export type ScheduleAction = Schemas["ScheduleAction"];
export type Weekday = Schemas["Weekday"];
export type Category = Schemas["Category"];

/** An effect's settings: values keyed by setting name, shaped by the effect's `params_schema`. */
export type Params = NonNullable<Scene["params"]>;

/** A request the server answered with an error status, carrying the message it sent. */
export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }

  get isUnauthorized(): boolean {
    return this.status === 401;
  }
}

interface ApiResult<Data> {
  data?: Data;
  error?: unknown;
  response: Response;
}

/** The response body of a request that answers with data, or an `ApiError`. */
export async function read<Data>(request: Promise<ApiResult<Data>>): Promise<Data> {
  const { data, error, response } = await request;
  if (!response.ok) {
    throw new ApiError(response.status, errorMessage(error, response));
  }
  if (data === undefined) {
    throw new ApiError(response.status, "The server answered without a body.");
  }
  return data;
}

/** Waits for a request that answers with no content, throwing an `ApiError` if it failed. */
export async function send(request: Promise<ApiResult<unknown>>): Promise<void> {
  const { error, response } = await request;
  if (!response.ok) {
    throw new ApiError(response.status, errorMessage(error, response));
  }
}

/** The message in a FastAPI error body: `detail` is a sentence, or a list of validation errors. */
function errorMessage(body: unknown, response: Response): string {
  if (typeof body === "object" && body !== null && "detail" in body) {
    const { detail } = body;
    if (typeof detail === "string") {
      return detail;
    }
    if (Array.isArray(detail)) {
      return detail.map(validationMessage).join(" ");
    }
  }
  return `The server answered ${String(response.status)} ${response.statusText}.`;
}

function validationMessage(item: unknown): string {
  if (typeof item === "object" && item !== null && "msg" in item && typeof item.msg === "string") {
    return item.msg;
  }
  return "The server rejected a value.";
}
