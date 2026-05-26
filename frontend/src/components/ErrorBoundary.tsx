import { Component, type ErrorInfo, type ReactNode } from 'react'

interface Props  { children: ReactNode }
interface State  { error: Error | null }

export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('[ErrorBoundary]', error, info.componentStack)
  }

  render() {
    if (this.state.error) {
      return (
        <div className="flex flex-col items-center justify-center h-screen gap-3 text-center px-6">
          <p className="text-bear text-lg font-semibold">Algo deu errado</p>
          <p className="text-muted text-sm">{this.state.error.message}</p>
          <button
            className="mt-2 px-4 py-1.5 rounded bg-surface border border-border text-sm text-secondary hover:text-primary transition-colors"
            onClick={() => this.setState({ error: null })}
          >
            Tentar novamente
          </button>
        </div>
      )
    }
    return this.props.children
  }
}
