'use strict';

const { isIP } = require('node:net');

// The deployment binds this to one reviewed API or CloudFront health endpoint.
// The module / Terraform selection controls scheduling separately.
function requestOptions(value) {
  if (typeof value !== 'string' || !value) {
    throw new Error('An approved endpoint is required');
  }
  const endpoint = new URL(value);
  if (endpoint.protocol !== 'https:' || endpoint.username || endpoint.password ||
      endpoint.search || endpoint.hash || endpoint.port ||
      !endpoint.hostname.includes('.') || isIP(endpoint.hostname) !== 0) {
    throw new Error('Use an HTTPS endpoint without credentials, query, fragment, or custom port');
  }
  return {
    protocol: 'https:',
    hostname: endpoint.hostname,
    port: 443,
    method: 'GET',
    path: endpoint.pathname,
    timeout: 5000,
  };
}

// Runtimes from syn-nodejs-puppeteer-11.0 on use the package name. The short name is deprecated.
function library() {
  try {
    return require('@aws/synthetics-puppeteer');
  } catch (error) {
    if (error.code !== 'MODULE_NOT_FOUND') {
      throw error;
    }
    return require('Synthetics');
  }
}

async function handler() {
  const opts = requestOptions(process.env.CANARY_ENDPOINT);
  const synthetics = library();
  await synthetics.executeHttpStep('https-health', opts, async response => {
    if (response.statusCode !== 200) {
      response.resume();
      throw new Error('Unhealthy canary response');
    }
    let size = 0;
    for await (const chunk of response) {
      size += chunk.length;
      if (size > 64 * 1024) {
        response.destroy();
        throw new Error('Canary response exceeded the health payload limit');
      }
    }
  }, {
    includeRequestHeaders: false,
    includeResponseHeaders: false,
    includeRequestBody: false,
    includeResponseBody: false,
  });
}

module.exports = { handler, requestOptions };
