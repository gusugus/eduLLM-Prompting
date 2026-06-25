const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = process.env.PORT || 3004;
const RAG_API_URL = process.env.RAG_API_URL || 'http://localhost:8085';
const RAG_API_TOKEN = process.env.RAG_API_TOKEN || '';

function getJwtFromCookie(req) {
    const cookieHeader = req.headers.cookie || '';
    const match = cookieHeader.match(/(?:^|;\s*)jwtToken=([^;]*)/);
    return match ? decodeURIComponent(match[1]) : null;
}

function getAuthHeader(req) {
    const jwt = getJwtFromCookie(req);
    const token = jwt || RAG_API_TOKEN;
    return token ? `Bearer ${token}` : null;
}

const server = http.createServer((req, res) => {
    console.log(`[Quizz] ${req.method} ${req.url}`);

    if (req.url === '/api/generate-quiz' && req.method === 'POST') {
        let body = '';
        req.on('data', chunk => body += chunk);
        req.on('end', () => {
            const authHeader = getAuthHeader(req);
            const options = {
                hostname: 'localhost',
                port: 8085,
                path: '/api/prompting/professor/generate-quiz',
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    ...(authHeader ? { 'Authorization': authHeader } : {}),
                },
            };
            const proxyReq = http.request(options, (proxyRes) => {
                let data = '';
                proxyRes.on('data', chunk => data += chunk);
                proxyRes.on('end', () => {
                    res.writeHead(proxyRes.statusCode, {
                        'Content-Type': 'application/json',
                        'Access-Control-Allow-Origin': '*',
                    });
                    res.end(data);
                });
            });
            proxyReq.on('error', (err) => {
                res.writeHead(500, { 'Content-Type': 'application/json' });
                res.end(JSON.stringify({ error: err.message }));
            });
            proxyReq.end(body);
        });
        return;
    }

    if (req.url === '/api/temas') {
        const authHeader = getAuthHeader(req);
        const urlObj = new URL(RAG_API_URL);
        const options = {
            hostname: urlObj.hostname,
            port: urlObj.port,
            path: '/api/rag/temas',
            method: 'GET',
            headers: {
                ...(authHeader ? { 'Authorization': authHeader } : {}),
            },
        };

        const proxyReq = http.request(options, (proxyRes) => {
            let data = '';
            proxyRes.on('data', chunk => data += chunk);
            proxyRes.on('end', () => {
                res.writeHead(proxyRes.statusCode, {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                });
                res.end(data);
            });
        });

        proxyReq.on('error', (err) => {
            res.writeHead(500, { 'Content-Type': 'application/json' });
            res.end(JSON.stringify({ error: err.message }));
        });

        proxyReq.end();
        return;
    }

    if (req.url === '/' || req.url === '/index.html') {
        const filePath = path.join(__dirname, 'index.html');
        fs.readFile(filePath, (err, content) => {
            if (err) {
                res.writeHead(500);
                res.end('Error loading index.html');
            } else {
                res.writeHead(200, { 'Content-Type': 'text/html' });
                res.end(content);
            }
        });
        return;
    }

    res.writeHead(404);
    res.end('Not found');
});

server.listen(PORT, () => {
    console.log(`\x1b[36m%s\x1b[0m`, `Quizz Web running at http://localhost:${PORT}`);
    console.log(`RAG API proxy → ${RAG_API_URL}`);
});
