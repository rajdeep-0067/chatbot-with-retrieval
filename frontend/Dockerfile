# Stage 1: Build React App
FROM node:24-alpine AS build

WORKDIR /app

# Copy package.json and package-lock.json
COPY package*.json ./

# Install dependencies
RUN npm ci

# Copy frontend source code
COPY . .

# Build application
RUN npm run build

# Stage 2: Serve static files with Nginx
FROM nginx:alpine

# Copy built React files to Nginx web root
COPY --from=build /app/dist /usr/share/nginx/html

# Copy custom Nginx configuration if needed (or use default)
# Expose HTTP port
EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
