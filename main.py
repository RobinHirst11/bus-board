#!/usr/bin/env python3
from flask import Flask, request, jsonify
import requests
from datetime import datetime, timedelta
from functools import lru_cache
import time

app = Flask(__name__)

class CachedRequest:
    def __init__(self, ttl_seconds):
        self.cache = {}
        self.ttl = ttl_seconds
    
    def get(self, url):
        now = time.time()
        if url in self.cache:
            data, timestamp = self.cache[url]
            if now - timestamp < self.ttl:
                return data
        
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        self.cache[url] = (data, now)
        return data

departures_cache = CachedRequest(30)  # 30 seconds
trip_cache = CachedRequest(300)  # 5 minutes
vehicle_cache = CachedRequest(300)  # 5 minutes

def get_next_bus(atco, service):
    """Get the next bus for a specific service at a stop"""
    url = f"https://nextbus.org.uk/api/v1/departures/?stop_id={atco}"
    data = departures_cache.get(url)
    
    buses = data.get('buses', [])
    service_buses = [b for b in buses if b.get('line') == service]
    
    if not service_buses:
        return None
    
    service_buses.sort(key=lambda x: x.get('expected', x.get('scheduled')))
    return service_buses[0]

def get_trip_details(trip_id):
    """Get journey details for a trip"""
    url = f"https://bustimes.org/api/vehiclejourneys/?trip={trip_id}&format=json"
    data = trip_cache.get(url)
    
    results = data.get('results', [])
    return results[0] if results else None

def get_vehicle_details(slug):
    """Get vehicle details by slug"""
    url = f"https://bustimes.org/api/vehicles/?format=json&slug={slug}"
    data = vehicle_cache.get(url)
    
    results = data.get('results', [])
    return results[0] if results else None

@app.route('/')
def bus_info():
    atco = request.args.get('atco')
    service = request.args.get('service')
    query = request.args.get('query')
    
    missing = []
    if not atco:
        missing.append('atco')
    if not service:
        missing.append('service')
    
    if missing:
        return jsonify({
            'error': 'Missing required parameters',
            'missing': missing,
            'example': '/?atco=450018537&service=542&query=next-arrival'
        }), 400
    
    if not query:
        return jsonify({
            'error': 'Missing query parameter',
            'available_queries': [
                'next-arrival', 'operator', 'fuel-type', 'livery', 
                'bus-type', 'registration', 'fleet-number', 'destination',
                'status', 'garage', 'all'
            ]
        }), 400
    
    try:
        bus = get_next_bus(atco, service)
        if not bus:
            return jsonify({
                'error': f'No buses found for service {service} at stop {atco}'
            }), 404
        
        if query == 'next-arrival':
            return jsonify({
                'scheduled': bus.get('scheduled'),
                'expected': bus.get('expected'),
                'destination': bus.get('destination'),
                'line': bus.get('line')
            })
        
        if query == 'destination':
            return jsonify({'destination': bus.get('destination')})
        
        if query == 'status':
            return jsonify({
                'status': bus.get('status'),
                'started': bus.get('started'),
                'type': bus.get('type')
            })
        
        trip_id = bus.get('trip')
        if not trip_id:
            return jsonify({'error': 'No trip ID available for this bus'}), 404
        
        trip = get_trip_details(trip_id)
        if not trip:
            return jsonify({'error': 'Trip details not found'}), 404
        
        vehicle_slug = trip.get('vehicle', {}).get('slug')
        if not vehicle_slug:
            return jsonify({'error': 'No vehicle information available'}), 404
        
        vehicle = get_vehicle_details(vehicle_slug)
        if not vehicle:
            return jsonify({'error': 'Vehicle details not found'}), 404
        
        if query == 'operator':
            return jsonify({
                'operator': vehicle.get('operator', {}).get('name'),
                'operator_id': vehicle.get('operator', {}).get('id'),
                'parent': vehicle.get('operator', {}).get('parent')
            })
        
        elif query == 'fuel-type':
            vehicle_type = vehicle.get('vehicle_type', {})
            return jsonify({
                'fuel': vehicle_type.get('fuel'),
                'electric': vehicle_type.get('electric', False)
            })
        
        elif query == 'livery':
            return jsonify({'livery': vehicle.get('livery')})
        
        elif query == 'bus-type':
            vehicle_type = vehicle.get('vehicle_type', {})
            return jsonify({
                'type': vehicle_type.get('name'),
                'double_decker': vehicle_type.get('double_decker', False),
                'coach': vehicle_type.get('coach', False)
            })
        
        elif query == 'registration':
            return jsonify({
                'registration': vehicle.get('reg'),
                'fleet_code': vehicle.get('fleet_code')
            })
        
        elif query == 'fleet-number':
            return jsonify({
                'fleet_number': vehicle.get('fleet_number'),
                'fleet_code': vehicle.get('fleet_code')
            })
        
        elif query == 'garage':
            return jsonify({'garage': vehicle.get('garage')})
        
        elif query == 'all':
            clean_bus = {
                'destination': bus.get('destination'),
                'expected': bus.get('expected'),
                'scheduled': bus.get('scheduled'),
                'line': bus.get('line'),
                'trip': bus.get('trip')
            }
            
            clean_trip = {
                'datetime': trip.get('datetime'),
                'destination': trip.get('destination'),
                'route_name': trip.get('route_name'),
                'trip_id': trip.get('trip_id'),
                'vehicle': {
                    'reg': trip.get('vehicle', {}).get('reg'),
                    'slug': trip.get('vehicle', {}).get('slug')
                }
            }
            
            vehicle_type = vehicle.get('vehicle_type', {})
            garage = vehicle.get('garage', {})
            operator = vehicle.get('operator', {})
            
            clean_vehicle = {
                'fleet_number': vehicle.get('fleet_number'),
                'reg': vehicle.get('reg'),
                'branding': vehicle.get('branding'),
                'vehicle_type': {
                    'name': vehicle_type.get('name'),
                    'fuel': vehicle_type.get('fuel'),
                    'double_decker': vehicle_type.get('double_decker'),
                    'coach': vehicle_type.get('coach'),
                    'electric': vehicle_type.get('electric')
                },
                'operator': {
                    'name': operator.get('name'),
                    'parent': operator.get('parent')
                },
                'garage': {
                    'code': garage.get('code'),
                    'name': garage.get('name')
                }
            }
            
            return jsonify({
                'bus': clean_bus,
                'trip': clean_trip,
                'vehicle': clean_vehicle
            })
        
        else:
            return jsonify({
                'error': f'Unknown query: {query}',
                'available_queries': [
                    'next-arrival', 'operator', 'fuel-type', 'livery',
                    'bus-type', 'registration', 'fleet-number', 'destination',
                    'status', 'garage', 'all'
                ]
            }), 400
    
    except requests.RequestException as e:
        return jsonify({'error': f'API request failed: {str(e)}'}), 502
    except Exception as e:
        return jsonify({'error': f'Internal error: {str(e)}'}), 500

@app.route('/health')
def health():
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
