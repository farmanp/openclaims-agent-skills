#!/usr/bin/env python3
"""
OpenClaims Dashboard HTTP Server

Serves the web UI and provides REST API endpoints.
No external dependencies - uses stdlib only.

Usage:
    python3 mcp-server/ui/serve.py [--port PORT]
"""

import sys
import json
import argparse
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from db import Database


class OpenClaimsHandler(SimpleHTTPRequestHandler):
    """HTTP request handler for OpenClaims dashboard."""

    def __init__(self, *args, db_instance=None, **kwargs):
        self.db = db_instance
        super().__init__(*args, **kwargs)

    def do_GET(self):
        """Handle GET requests."""
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        query_params = parse_qs(parsed_url.query)

        # API endpoints
        if path.startswith('/api/'):
            self.handle_api(path, query_params)
        # Static files
        else:
            # Serve from ui/ directory
            if path == '/' or path == '':
                self.path = '/index.html'
            super().do_GET()

    def handle_api(self, path, query_params):
        """Handle API endpoints."""
        try:
            if path == '/api/claims':
                self.handle_get_claims(query_params)
            elif path.startswith('/api/claims/') and path.endswith('/lifecycle'):
                claim_id = path.split('/')[3]
                self.handle_get_lifecycle(claim_id)
            elif path == '/api/graph':
                self.handle_get_graph(query_params)
            elif path == '/api/stats':
                self.handle_get_stats(query_params)
            else:
                self.send_json_response({'error': 'Not found'}, 404)

        except Exception as e:
            self.send_json_response({'error': str(e)}, 500)

    def handle_get_claims(self, query_params):
        """GET /api/claims - Query claims with filters."""
        # Extract query parameters
        claim_type = self.get_param(query_params, 'claim_type')
        confidence = self.get_param(query_params, 'confidence')
        source_type = self.get_param(query_params, 'source_type')
        search_text = self.get_param(query_params, 'search_text')
        limit = int(self.get_param(query_params, 'limit', '50'))
        offset = int(self.get_param(query_params, 'offset', '0'))

        # Query database
        results, total = self.db.query_claims(
            claim_type=claim_type,
            confidence=confidence,
            source_type=source_type,
            search_text=search_text,
            limit=limit,
            offset=offset
        )

        self.send_json_response({
            'results': results,
            'total': total,
            'limit': limit,
            'offset': offset
        })

    def handle_get_lifecycle(self, claim_id):
        """GET /api/claims/:id/lifecycle - Get claim lifecycle."""
        # Get claim
        claim = self.db.get_claim(claim_id)
        if not claim:
            self.send_json_response({'error': f'Claim not found: {claim_id}'}, 404)
            return

        # Get events
        events = self.db.get_events_for_claim(claim_id)

        # Build response
        lifecycle = []
        for event in events:
            lifecycle.append({
                'event_type': event['event_type'],
                'event_id': event['event_id'],
                'timestamp': event['timestamp'],
                'confidence': event.get('confidence'),
                'lifecycle_status': event.get('lifecycle_status'),
                'method': event.get('method'),
                'emitter_type': event.get('emitter_type'),
                'emitter_id': event.get('emitter_id'),
                'source_uri': event.get('source_uri'),
                'source_type': event.get('source_type'),
            })

        # Get current status from latest event
        latest = events[-1] if events else {}

        # Parse subjects
        subjects = json.loads(claim.get('subjects') or '[]')

        self.send_json_response({
            'claim_id': claim_id,
            'claim_text': claim['claim_text'],
            'claim_type': claim['claim_type'],
            'asserted_date': claim.get('asserted_date'),
            'subjects': subjects,
            'lifecycle': lifecycle,
            'current_status': latest.get('lifecycle_status', 'unknown'),
            'current_confidence': latest.get('confidence', 'unknown'),
            'event_count': len(lifecycle)
        })

    def handle_get_graph(self, query_params):
        """GET /api/graph - Get graph data."""
        max_depth = int(self.get_param(query_params, 'max_depth', '2'))
        filter_by_subject = self.get_param(query_params, 'filter_by_subject')

        # Build graph
        graph = self.db.get_claim_graph(
            max_depth=max_depth,
            filter_by_subject=[filter_by_subject] if filter_by_subject else None
        )

        # Add counts
        graph['node_count'] = len(graph.get('nodes', []))
        graph['edge_count'] = len(graph.get('edges', []))

        self.send_json_response(graph)

    def handle_get_stats(self, query_params):
        """GET /api/stats - Get statistics."""
        group_by = self.get_param(query_params, 'group_by', 'claim_type')

        stats = self.db.get_stats(group_by=group_by)

        # Calculate total
        total = sum(row['count'] for row in stats)

        self.send_json_response({
            'group_by': group_by,
            'stats': stats,
            'total_claims': total
        })

    def send_json_response(self, data, status_code=200):
        """Send JSON response."""
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode())

    def get_param(self, params, key, default=None):
        """Get query parameter value."""
        values = params.get(key, [])
        return values[0] if values else default

    def log_message(self, format, *args):
        """Override to customize logging."""
        # Log requests
        sys.stdout.write(f"[{self.log_date_time_string()}] {format % args}\n")


def create_handler(db_instance):
    """Create request handler with database instance."""
    def handler(*args, **kwargs):
        OpenClaimsHandler(*args, db_instance=db_instance, **kwargs)
    return handler


def main():
    """Start HTTP server."""
    parser = argparse.ArgumentParser(description='OpenClaims Dashboard Server')
    parser.add_argument('--port', type=int, default=8080, help='Port to listen on (default: 8080)')
    parser.add_argument('--db-path', help='Path to database file')
    args = parser.parse_args()

    # Initialize database
    db_path = args.db_path or str(Path(__file__).parent.parent / 'openclaims.db')
    db = Database(db_path)

    # Check if database exists
    if not Path(db.db_path).exists():
        print(f"✗ Database not found: {db.db_path}")
        print("  Initialize with: python3 mcp-server/server.py")
        sys.exit(1)

    # Change to ui directory for serving static files
    ui_dir = Path(__file__).parent
    import os
    os.chdir(ui_dir)

    # Create handler with database
    handler = create_handler(db)

    # Start server
    try:
        server = HTTPServer(('0.0.0.0', args.port), handler)
        print(f"✓ OpenClaims Dashboard Server started")
        print(f"✓ Database: {db.db_path}")
        print(f"✓ Listening on http://localhost:{args.port}")
        print(f"✓ Press Ctrl+C to stop\n")
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n✓ Server stopped")
        sys.exit(0)
    except OSError as e:
        if e.errno == 48:  # Address already in use
            print(f"✗ Port {args.port} is already in use")
            print(f"  Try a different port: python3 serve.py --port 8081")
        else:
            print(f"✗ Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
