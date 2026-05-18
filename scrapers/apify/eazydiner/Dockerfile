FROM apify/actor-node:18
COPY package.json ./
RUN npm install --include=dev
COPY . ./
CMD npm start
