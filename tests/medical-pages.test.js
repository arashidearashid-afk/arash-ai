import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const [doctor, nurse, home, controller] = await Promise.all([
  readFile(new URL("../doctor.html", import.meta.url), "utf8"),
  readFile(new URL("../nurse.html", import.meta.url), "utf8"),
  readFile(new URL("../index.html", import.meta.url), "utf8"),
  readFile(new URL("../src/medical/page.js", import.meta.url), "utf8")
]);

test("doctor and nurse have separate standalone pages and fixed roles", () => {
  assert.match(doctor, /data-medical-role="doctor"/);
  assert.match(nurse, /data-medical-role="nurse"/);
  assert.notEqual(doctor, nurse);
  assert.match(doctor, /دکتر هوشمند آرش/);
  assert.match(nurse, /پرستار هوشمند آرش/);
  assert.match(doctor, /داشبورد پزشکی هوشمند/);
  assert.match(nurse, /داشبورد سلامت نئونی/);
});

test("dedicated medical pages link to each other and use the shared medical API controller", () => {
  assert.match(doctor, /href="\.\/nurse\.html"/);
  assert.match(nurse, /href="\.\/doctor\.html"/);
  assert.match(doctor, /src="\.\/src\/medical\/page\.js"/);
  assert.match(nurse, /src="\.\/src\/medical\/page\.js"/);
  assert.match(controller, /role,/);
  assert.match(controller, /action: "medical-assist"/);
});

test("home doctor and nurse buttons navigate to their dedicated pages", () => {
  assert.match(home, /window\.location\.href='\.\/doctor\.html'/);
  assert.match(home, /window\.location\.href='\.\/nurse\.html'/);
});
