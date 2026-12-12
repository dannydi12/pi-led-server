/**
 * Reads an effect's `params_schema` (the JSON Schema pydantic writes for its settings) into a
 * list of typed fields, one per setting, that the settings form draws a control for.
 *
 * The schema arrives as untyped JSON, so every keyword this relies on is checked with a type
 * guard as it's read. `$ref`s point into the schema's own `$defs`; keywords written beside a
 * `$ref` (a field's `default` or `description`) take precedence over the definition's.
 */

import type { Params } from "../../api/client";

type JsonObject = Readonly<Record<string, unknown>>;

function isJsonObject(value: unknown): value is JsonObject {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isJsonArray(value: unknown): value is readonly unknown[] {
  return Array.isArray(value);
}

function isString(value: unknown): value is string {
  return typeof value === "string";
}

interface FieldBase {
  key: string;
  label: string;
  description: string | undefined;
}

/** One colour, or a palette of colours: an effect's `paint` setting. */
export type Paint = { kind: "color"; color: string } | { kind: "palette"; palette: string };

type FieldKind =
  | { kind: "number"; minimum: number; maximum: number; step: number }
  | { kind: "choice"; options: string[] }
  | { kind: "palette"; palettes: string[] }
  | { kind: "color" }
  | { kind: "boolean" }
  | { kind: "paint"; palettes: string[] }
  | { kind: "unsupported" };

export type SettingField = FieldBase & FieldKind;

/** The fields of an effect's settings, in the order the effect declares them. */
export function settingFields(paramsSchema: JsonObject, paletteIds: ReadonlySet<string>): SettingField[] {
  const definitions = objectAt(paramsSchema, "$defs");
  return Object.entries(objectAt(paramsSchema, "properties")).map(([key, property]) => {
    const schema = resolve(requireObject(property, key), definitions);
    const description = schema["description"];
    const base: FieldBase = {
      key,
      label: labelFor(key),
      description: typeof description === "string" ? description : undefined,
    };
    return { ...base, ...classify(schema, definitions, paletteIds) };
  });
}

/** `params` with every setting it leaves out at its default, as the server fills them in. */
export function withDefaults(paramsSchema: JsonObject, params: Params | undefined): Params {
  return { ...defaultParams(paramsSchema), ...params };
}

function defaultParams(paramsSchema: JsonObject): Params {
  const definitions = objectAt(paramsSchema, "$defs");
  return Object.fromEntries(
    Object.entries(objectAt(paramsSchema, "properties")).map(([key, property]) => [
      key,
      resolve(requireObject(property, key), definitions)["default"],
    ]),
  );
}

function classify(schema: JsonObject, definitions: JsonObject, paletteIds: ReadonlySet<string>): FieldKind {
  const type = schema["type"];
  const minimum = schema["minimum"];
  const maximum = schema["maximum"];
  if (
    (type === "number" || type === "integer") &&
    typeof minimum === "number" &&
    typeof maximum === "number"
  ) {
    return { kind: "number", minimum, maximum, step: stepFor(schema, type, minimum, maximum) };
  }
  if (type === "boolean") {
    return { kind: "boolean" };
  }
  if (type === "string" && schema["format"] === "color") {
    return { kind: "color" };
  }
  const options = stringEnum(schema);
  if (options !== undefined) {
    if (options.every((option) => paletteIds.has(option))) {
      return { kind: "palette", palettes: options };
    }
    return { kind: "choice", options };
  }
  const paintPalettes = paintPalettesOf(schema, definitions);
  if (paintPalettes !== undefined) {
    return { kind: "paint", palettes: paintPalettes };
  }
  return { kind: "unsupported" };
}

/** The schema's own `step` if it has one; otherwise whole numbers, or a hundredth of the range. */
function stepFor(schema: JsonObject, type: "number" | "integer", minimum: number, maximum: number): number {
  const step = schema["step"];
  if (typeof step === "number") {
    return step;
  }
  if (type === "integer") {
    return 1;
  }
  return (maximum - minimum) / 100;
}

function stringEnum(schema: JsonObject): string[] | undefined {
  const options = schema["enum"];
  if (!isJsonArray(options) || !options.every(isString)) {
    return undefined;
  }
  return [...options];
}

/**
 * A paint setting is a `oneOf` discriminated by `kind`: a `color` variant holding a `color`
 * string, and a `palette` variant holding a `palette` from an enum. Returns that enum's options.
 */
function paintPalettesOf(schema: JsonObject, definitions: JsonObject): string[] | undefined {
  const discriminator = schema["discriminator"];
  const variants = schema["oneOf"];
  if (!isJsonObject(discriminator) || discriminator["propertyName"] !== "kind" || !isJsonArray(variants)) {
    return undefined;
  }
  const variantsByKind = new Map(
    variants.map((variant) => {
      const properties = objectAt(
        resolve(requireObject(variant, "paint variant"), definitions),
        "properties",
      );
      return [objectAt(properties, "kind")["const"], properties];
    }),
  );
  const colorVariant = variantsByKind.get("color");
  const paletteVariant = variantsByKind.get("palette");
  if (variantsByKind.size !== 2 || colorVariant === undefined || paletteVariant === undefined) {
    return undefined;
  }
  const palette = paletteVariant["palette"];
  if (!("color" in colorVariant) || !isJsonObject(palette)) {
    return undefined;
  }
  return stringEnum(resolve(palette, definitions));
}

function resolve(schema: JsonObject, definitions: JsonObject): JsonObject {
  const reference = schema["$ref"];
  if (typeof reference !== "string") {
    return schema;
  }
  const prefix = "#/$defs/";
  if (!reference.startsWith(prefix)) {
    throw new Error(`The settings schema refers to ${reference}, outside its own definitions.`);
  }
  const name = reference.slice(prefix.length);
  const target = requireObject(definitions[name], reference);
  const siblings = Object.fromEntries(Object.entries(schema).filter(([key]) => key !== "$ref"));
  return { ...resolve(target, definitions), ...siblings };
}

function objectAt(schema: JsonObject, key: string): JsonObject {
  const value = schema[key];
  if (value === undefined) {
    return {};
  }
  return requireObject(value, key);
}

function requireObject(value: unknown, name: string): JsonObject {
  if (!isJsonObject(value)) {
    throw new Error(`The settings schema's ${name} isn't an object.`);
  }
  return value;
}

/** A setting or option name as words: `seconds_per_sweep` becomes "Seconds per sweep". */
export function labelFor(key: string): string {
  const words = key.replaceAll("_", " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/** A setting's value, which must be a number. */
export function numberAt(params: Params, key: string): number {
  const value = params[key];
  if (typeof value !== "number") {
    throw new Error(`The setting ${key} should be a number.`);
  }
  return value;
}

export function stringAt(params: Params, key: string): string {
  const value = params[key];
  if (typeof value !== "string") {
    throw new Error(`The setting ${key} should be text.`);
  }
  return value;
}

export function booleanAt(params: Params, key: string): boolean {
  const value = params[key];
  if (typeof value !== "boolean") {
    throw new Error(`The setting ${key} should be on or off.`);
  }
  return value;
}

export function paintAt(params: Params, key: string): Paint {
  const value = params[key];
  if (isJsonObject(value)) {
    const { kind, color, palette } = value;
    if (kind === "color" && typeof color === "string") {
      return { kind, color };
    }
    if (kind === "palette" && typeof palette === "string") {
      return { kind, palette };
    }
  }
  throw new Error(`The setting ${key} should be a colour or a palette.`);
}
