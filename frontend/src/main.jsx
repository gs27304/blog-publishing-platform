// Import React to build the user interface using components.
import React from "react";

// Import createRoot to create a root for rendering
// the React application inside the HTML document.
import { createRoot } from "react-dom/client";

// Import the main App component, which contains
// the overall structure of the frontend application.
import App from "./app";

// Import the global CSS file to apply styling
// such as colors, fonts, spacing, and layouts.
import "./style.css";

// Find the HTML element with the ID "root"
// and create a React root inside that element.
createRoot(
    document.getElementById("root")
).render(
    // Render the main App component inside the root element.
    // This displays the React application in the browser.
    <App />
);