import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit'
import { apiClient } from '@/lib/api'

// API URL - use environment variable or default to localhost
const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8002'

interface AuthState {
  user: any | null
  token: string | null
  refreshToken: string | null
  isAuthenticated: boolean
  loading: boolean
  error: string | null
}

const initialState: AuthState = {
  user: null,
  token: typeof window !== 'undefined' ? localStorage.getItem('token') : null,
  refreshToken: typeof window !== 'undefined' ? localStorage.getItem('refreshToken') : null,
  isAuthenticated: typeof window !== 'undefined' ? !!localStorage.getItem('token') : false,
  loading: false,
  error: null,
}

export const login = createAsyncThunk(
  'auth/login',
  async (credentials: { email: string; password: string }, { rejectWithValue }) => {
    try {
      const response = await apiClient.post('/auth/login', credentials)
      // Fetch user info after login
      const token = response.data.access_token
      const userResponse = await apiClient.get('/auth/me', {
        headers: { Authorization: `Bearer ${token}` }
      })
      return {
        ...response.data,
        user: userResponse.data
      }
    } catch (error: any) {
      if (error.response) {
        return rejectWithValue(error.response.data?.detail || error.response.data?.message || 'Login failed')
      } else if (error.request) {
        return rejectWithValue('Cannot connect to server. Is the backend running at ' + API_URL + '?')
      } else {
        return rejectWithValue(error.message || 'Login failed')
      }
    }
  }
)

export const register = createAsyncThunk(
  'auth/register',
  async (userData: any, { rejectWithValue }) => {
    try {
      const response = await apiClient.post('/auth/register', userData)
      return response.data
    } catch (error: any) {
      if (error.response) {
        // Server responded with error
        return rejectWithValue(error.response.data?.detail || error.response.data?.message || 'Registration failed')
      } else if (error.request) {
        // Request made but no response
        return rejectWithValue('Cannot connect to server. Is the backend running at ' + API_URL + '?')
      } else {
        // Something else happened
        return rejectWithValue(error.message || 'Registration failed')
      }
    }
  }
)

const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    logout: (state) => {
      state.user = null
      state.token = null
      state.refreshToken = null
      state.isAuthenticated = false
      if (typeof window !== 'undefined') {
        localStorage.removeItem('token')
        localStorage.removeItem('refreshToken')
      }
    },
    setCredentials: (state, action: PayloadAction<{ token: string; refreshToken: string }>) => {
      state.token = action.payload.token
      state.refreshToken = action.payload.refreshToken
      state.isAuthenticated = true
      if (typeof window !== 'undefined') {
        localStorage.setItem('token', action.payload.token)
        localStorage.setItem('refreshToken', action.payload.refreshToken)
      }
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(login.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(login.fulfilled, (state, action) => {
        state.loading = false
        state.isAuthenticated = true
        state.token = action.payload.access_token
        state.refreshToken = action.payload.refresh_token
        state.user = action.payload.user
        if (typeof window !== 'undefined') {
          localStorage.setItem('token', action.payload.access_token)
          localStorage.setItem('refreshToken', action.payload.refresh_token)
        }
      })
      .addCase(login.rejected, (state, action) => {
        state.loading = false
        state.error = typeof action.payload === 'string' ? action.payload : (action.error.message || 'Login failed')
      })
      .addCase(register.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(register.fulfilled, (state, action) => {
        state.loading = false
        state.user = action.payload
      })
      .addCase(register.rejected, (state, action) => {
        state.loading = false
        state.error = typeof action.payload === 'string' ? action.payload : (action.error.message || 'Registration failed')
      })
  },
})

export const { logout, setCredentials } = authSlice.actions
export default authSlice.reducer

