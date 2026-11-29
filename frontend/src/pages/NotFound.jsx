import { Link } from 'react-router-dom'
import { EmptyState } from '../components/Loader'

export default function NotFound() {
  return (
    <EmptyState title="Page not found">
      <p className="muted">The page you are looking for doesn't exist.</p>
      <Link to="/" className="btn btn-primary">
        Go home
      </Link>
    </EmptyState>
  )
}
