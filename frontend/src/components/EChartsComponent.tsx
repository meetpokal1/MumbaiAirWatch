import React, { useEffect, useRef } from 'react'
import * as echarts from 'echarts'

interface EChartsComponentProps {
  option: echarts.EChartsOption | Record<string, any>
  style?: React.CSSProperties
  className?: string
  loading?: boolean
}

export const EChartsComponent: React.FC<EChartsComponentProps> = ({
  option,
  style = { height: '360px', width: '100%' },
  className = '',
  loading = false,
}) => {
  const chartRef = useRef<HTMLDivElement>(null)
  const chartInstance = useRef<echarts.ECharts | null>(null)

  useEffect(() => {
    if (!chartRef.current) return

    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, undefined, {
        renderer: 'canvas',
      })
    }

    const chart = chartInstance.current
    if (loading) {
      chart.showLoading({
        text: 'Rendering observations...',
        color: '#0f766e',
        textColor: '#334155',
        maskColor: 'rgba(255, 255, 255, 0.8)',
      })
    } else {
      chart.hideLoading()
      chart.setOption(option, true)
    }

    const handleResize = () => {
      chart.resize()
    }

    const resizeObserver = new ResizeObserver(() => {
      chart.resize()
    })
    resizeObserver.observe(chartRef.current)

    window.addEventListener('resize', handleResize)

    return () => {
      window.removeEventListener('resize', handleResize)
      resizeObserver.disconnect()
      chart.dispose()
      chartInstance.current = null
    }
  }, [option, loading])

  return <div ref={chartRef} style={style} className={className} />
}
