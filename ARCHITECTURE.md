# Twiggy Genie — System Architecture

## 1. Overview

Twiggy Genie is an MCP-powered food ordering system that allows AI assistants and the web application to interact with restaurant discovery, menus, carts and order management.

### Technology Stack

- Backend: Python, FastAPI, SQLAlchemy
- Database: SQLite
- MCP: FastMCP, Streamable HTTP
- Frontend: React, Vite
- Dataset: 120 restaurants and 3,000 dishes across 6 Indian cities

## 2. System Architecture Diagram

```mermaid
flowchart TD
    U[User] --> F[React + Vite Frontend]
    A[AI Assistant / MCP Client] --> M[MCP Server]
    F --> B[FastAPI Commerce API]
    M -->|Authenticated REST requests| B
    B --> G[Business Rules and Validation]
    G --> D[(SQLite Database)]
    B --> R[Order and Tracking Responses]
    R --> F
    R --> M
    E[Evaluation Scripts] --> M