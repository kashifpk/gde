FROM node:20-alpine

WORKDIR /app

# Install bun
RUN npm install -g bun

# Copy dependency files
COPY package.json bun.lock* ./

# Install dependencies
RUN bun install --frozen-lockfile

# Copy application code
COPY . .

# Expose port
EXPOSE 3333

# Development command
CMD ["bun", "run", "dev", "--host", "0.0.0.0"]