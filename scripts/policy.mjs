// Disposable local policy store for machines without the native vector extension.
// Employee data and tickets stay in the separate PostgreSQL cluster.
import { PGlite } from '@electric-sql/pglite';
import { vector } from '@electric-sql/pglite-pgvector';
import { PGLiteSocketServer } from '@electric-sql/pglite-socket';

const db = await PGlite.create({extensions: {vector}});
await db.exec(`
  CREATE EXTENSION vector;
  CREATE TABLE policies (section text PRIMARY KEY, document text NOT NULL,
    body text NOT NULL, model text NOT NULL, embedding vector(768));
`);
const server = new PGLiteSocketServer({db, host: '127.0.0.1', port: 55455});
await server.start();
console.log('ready');
process.stdin.resume();
process.stdin.on('end', async () => {
  await server.stop();
  await db.close();
});
