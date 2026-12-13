FROM mcr.microsoft.com/playwright:v1.66.0-noble
WORKDIR /qa
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY browser.mjs smoke.mjs ./
USER pwuser
ENTRYPOINT ["node", "browser.mjs"]
