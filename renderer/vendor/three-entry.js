// Bundled to vendor/three.js (an IIFE exposing window.THREE) by "npm install" so scene files,
// which the renderer injects as classic scripts, can use Three.js without a module loader.
import * as THREE from "three";

window.THREE = THREE;
