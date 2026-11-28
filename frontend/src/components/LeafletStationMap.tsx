import React, { useEffect, useRef } from 'react'
import L from 'leaflet'
import type { Manifest } from '@/types'

interface LeafletStationMapProps {
  manifest: Manifest | null
  className?: string
}

export const LeafletStationMap: React.FC<LeafletStationMapProps> = ({ manifest, className = '' }) => {
  const mapContainerRef = useRef<HTMLDivElement>(null)
  const mapInstanceRef = useRef<L.Map | null>(null)

  useEffect(() => {
    if (!mapContainerRef.current || !manifest) return

    if (!mapInstanceRef.current) {
      // Center roughly around Mumbai (19.12, 72.88)
      const map = L.map(mapContainerRef.current, {
        center: [19.135, 72.885],
        zoom: 11,
        scrollWheelZoom: false,
      })

      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 18,
      }).addTo(map)

      // Custom marker icon helper
      const createCustomIcon = (color: string, label: string) =>
        L.divIcon({
          className: 'custom-map-marker',
          html: `
            <div style="background-color: ${color}; width: 26px; height: 26px; border-radius: 50%; border: 2px solid white; box-shadow: 0 2px 4px rgba(0,0,0,0.3); display: flex; align-items: center; justify-content: center; color: white; font-size: 11px; font-weight: bold;">
              ${label}
            </div>
          `,
          iconSize: [26, 26],
          iconAnchor: [13, 13],
        })

      // 1. Add Ground CAAQMS Stations (Teal markers)
      manifest.stations.forEach((st) => {
        const marker = L.marker([st.latitude, st.longitude], {
          icon: createCustomIcon('#0d9488', 'ST'),
        }).addTo(map)

        marker.bindPopup(`
          <div style="font-family: sans-serif; font-size: 12px; line-height: 1.4; min-width: 180px;">
            <p style="font-weight: bold; color: #0f172a; margin-bottom: 4px;">${st.station_name}</p>
            <p style="color: #0f766e; margin: 0; font-family: monospace;">ID: ${st.station_id}</p>
            <p style="color: #475569; margin: 2px 0;"><strong>Coordinates:</strong> ${st.latitude.toFixed(4)}°N, ${st.longitude.toFixed(4)}°E</p>
            <p style="color: #475569; margin: 2px 0;"><strong>Environment:</strong> ${st.environment_type}</p>
            <p style="color: #64748b; font-size: 11px; margin-top: 4px;">Ground In-Situ Continuous Monitoring Station</p>
          </div>
        `)
      })

      // 2. Add Regional ERA5 Reanalysis Grid Coordinate (Purple Diamond marker)
      const era5 = manifest.era5_reanalysis_metadata
      const era5Marker = L.marker(
        [era5.resolved_grid_coordinates.latitude, era5.resolved_grid_coordinates.longitude],
        {
          icon: createCustomIcon('#7e22ce', 'E5'),
        }
      ).addTo(map)

      era5Marker.bindPopup(`
        <div style="font-family: sans-serif; font-size: 12px; line-height: 1.4; min-width: 210px;">
          <p style="font-weight: bold; color: #581c87; margin-bottom: 4px;">ECMWF ERA5 Reanalysis Grid Point</p>
          <p style="color: #475569; margin: 2px 0;"><strong>Resolved Point:</strong> ${era5.resolved_grid_coordinates.latitude.toFixed(6)}°N, ${era5.resolved_grid_coordinates.longitude.toFixed(6)}°E</p>
          <p style="color: #475569; margin: 2px 0;"><strong>Elevation:</strong> ${era5.elevation_m}m</p>
          <p style="color: #475569; margin: 2px 0;"><strong>Native Resolution:</strong> ~31 km grid cell</p>
          <p style="background: #f3e8ff; border-left: 3px solid #9333ea; padding: 4px 6px; font-size: 11px; color: #581c87; margin-top: 6px;">
            <strong>Mesoscale Context:</strong> Represents atmospheric boundary layer & ventilation across the Mumbai air basin. Not a localized surface weather station.
          </p>
        </div>
      `)

      mapInstanceRef.current = map
      setTimeout(() => {
        if (mapInstanceRef.current) {
          mapInstanceRef.current.invalidateSize()
        }
      }, 150)
    }

    return () => {
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove()
        mapInstanceRef.current = null
      }
    }
  }, [manifest])

  return (
    <div className={`relative rounded-xl overflow-hidden border border-slate-200 shadow-sm bg-slate-100 ${className}`}>
      <div ref={mapContainerRef} className="w-full h-full min-h-[320px]" />
      
      {/* Legend overlay */}
      <div className="absolute bottom-3 left-3 z-[1000] bg-white/95 backdrop-blur-xs p-2.5 rounded-lg border border-slate-200 shadow-md text-xs space-y-1.5 pointer-events-auto">
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded-full bg-teal-600 border border-white shadow-2xs"></span>
          <span className="font-medium text-slate-800">Ground CAAQMS Stations (3)</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded-full bg-purple-700 border border-white shadow-2xs"></span>
          <span className="font-medium text-slate-800">ERA5 Reanalysis Grid Cell (0.25°)</span>
        </div>
      </div>
    </div>
  )
}
