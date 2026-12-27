import { useState } from 'react'
import './App.css'

const API_BASE_URL = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')
const apiFetch = (path, options) => fetch(`${API_BASE_URL}${path}`, options)

import biryaniImg from './assets/food/biryani.jpg'
import dosaImg from './assets/food/dosa.jpg'
import pizzaImg from './assets/food/pizza.jpg'
import burgerImg from './assets/food/burger.jpg'
import defaultFoodImg from './assets/food/default-food.jpg'

// Automatically loads individual dish images when they exist.
const dishImages = import.meta.glob(
  './assets/food/dishes/*.jpg',
  {
    eager: true,
    query: '?url',
    import: 'default',
  }
)

function getDishImage(dishId, name, vegType = '') {
  const imagePath = `./assets/food/dishes/${dishId}.jpg`

  if (dishImages[imagePath]) {
    return dishImages[imagePath]
  }

  const dish = (name || '').toLowerCase()

  if (dish.includes('biryani')) return biryaniImg
  if (dish.includes('dosa')) return dosaImg
  if (dish.includes('pizza')) return pizzaImg
  if (dish.includes('burger')) return burgerImg

  return defaultFoodImg
}

function App() {
  const [diet, setDiet] = useState('veg')
  const [city, setCity] = useState('Hyderabad')
  const [budget, setBudget] = useState(500)
  const [allergens, setAllergens] = useState('')
  const [token, setToken] = useState('')
  const [restaurants, setRestaurants] = useState([])
  const [selectedRestaurant, setSelectedRestaurant] = useState(null)
  const [menu, setMenu] = useState([])
  const [cart, setCart] = useState(null)
  const [orderResult, setOrderResult] = useState(null)
  const [trackingOrder, setTrackingOrder] = useState(null)
  const [orderIdInput, setOrderIdInput] = useState('')
  const [searchText, setSearchText] = useState('')
  const [showCart, setShowCart] = useState(false)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState('')

  const headers = {
    'Content-Type': 'application/json',
    Authorization: `Bearer ${token}`,
  }

  const createProfile = async () => {
    try {
      const response = await apiFetch('/api/eval/token', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          diet,
          city,
          budget: Number(budget),
          allergens: allergens.split(',').map(a => a.trim()).filter(Boolean),
        }),
      })

      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Profile failed')

      setToken(data.token)
      setMessage('Welcome to Twiggy Genie!')
    } catch (error) {
      alert(error.message)
    }
  }

  const searchRestaurants = async () => {
    if (!token) return alert('Create your profile first')

    try {
      setLoading(true)
      setShowCart(false)
      setTrackingOrder(null)

      const response = await apiFetch(
        `/api/restaurants?city=${encodeURIComponent(city)}&search=${encodeURIComponent(searchText)}`,
        { headers }
      )

      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Search failed')

      setRestaurants(Array.isArray(data) ? data : data.restaurants || [])
      setSelectedRestaurant(null)
      setMenu([])
      setMessage('Restaurants found')
    } catch (error) {
      alert(error.message)
    } finally {
      setLoading(false)
    }
  }

  const openMenu = async (restaurant) => {
    try {
      setSelectedRestaurant(restaurant)
      setShowCart(false)
      setTrackingOrder(null)

      const response = await apiFetch(
        `/api/restaurants/${restaurant.id}/menu`,
        { headers }
      )

      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Menu failed')

      setMenu(Array.isArray(data) ? data : data.menu || [])
    } catch (error) {
      alert(error.message)
    }
  }

  const addToCart = async (dish) => {
    try {
      const response = await apiFetch('/api/cart/add', {
        method: 'POST',
        headers,
        body: JSON.stringify({
          dish_id: dish.id,
          quantity: 1,
        }),
      })

      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Add to cart failed')

      setMessage(`${dish.name} added to cart`)
      await viewCart()
    } catch (error) {
      alert(error.message)
    }
  }

  const viewCart = async () => {
    try {
      const response = await apiFetch('/api/cart', { headers })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Cart failed')

      setCart(data)
      setShowCart(true)
      setSelectedRestaurant(null)
      setTrackingOrder(null)
    } catch (error) {
      alert(error.message)
    }
  }

  const removeCartItem = async (dishId) => {
    try {
      const response = await apiFetch(`/api/cart/items/${dishId}`, {
        method: 'DELETE',
        headers,
      })

      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Remove failed')

      await viewCart()
    } catch (error) {
      alert(error.message)
    }
  }

  const previewOrder = async () => {
    try {
      const response = await apiFetch('/api/orders/preview', {
        method: 'POST',
        headers,
      })

      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Preview failed')

      if (!data.confirmation_id) {
        alert('High-value order requires additional confirmation.')
        return
      }

      const confirmOrder = window.confirm(
        `Order total: \u20B9${data.total}\nPlace this order?`
      )

      if (!confirmOrder) return

      const placeResponse = await apiFetch('/api/orders/place', {
        method: 'POST',
        headers,
        body: JSON.stringify({
          confirmation_id: data.confirmation_id,
        }),
      })

      const placed = await placeResponse.json()
      if (!placeResponse.ok) {
        throw new Error(placed.detail || 'Order placement failed')
      }

      setOrderResult(placed)
      setOrderIdInput(String(placed.order_id))
      setShowCart(false)
      setTrackingOrder(null)
      setMessage('Order placed successfully!')
    } catch (error) {
      alert(error.message)
    }
  }

  const trackOrder = async (id) => {
    const orderId = String(id || orderIdInput).trim()

    if (!orderId) {
      alert('Please enter your Order ID')
      return
    }

    if (!token) {
      alert('Please create your profile first')
      return
    }

    try {
      setLoading(true)

      const response = await apiFetch(`/api/orders/${orderId}`, {
        headers,
      })

      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Tracking failed')

      setTrackingOrder(data)

      setOrderResult((previous) => {
        if (
          previous &&
          String(previous.order_id) === String(data.order_id)
        ) {
          return {
            ...previous,
            ...data,
          }
        }

        return previous
      })

      setOrderIdInput(orderId)
      setShowCart(false)
      setSelectedRestaurant(null)
      setMessage('Order tracking loaded')
    } catch (error) {
      alert(error.message)
    } finally {
      setLoading(false)
    }
  }

  const advanceTracking = async () => {
    if (!trackingOrder) return

    try {
      const response = await apiFetch(
        `/api/orders/${trackingOrder.order_id}/advance`,
        { method: 'POST', headers }
      )

      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Update failed')

      await trackOrder(trackingOrder.order_id)
    } catch (error) {
      alert(error.message)
    }
  }

  const statusSteps = [
    'PLACED',
    'ACCEPTED',
    'PREPARING',
    'OUT_FOR_DELIVERY',
    'DELIVERED',
  ]

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <h2><span aria-hidden="true">{'\u{1F33F}'}</span> Twiggy Genie</h2>
          <p>Your food, your way.</p>
        </div>

        <nav className="sidebar-menu" aria-label="Main navigation">
          <button
            className="nav-item"
            onClick={() => {
              setShowCart(false)
              setTrackingOrder(null)
              setSelectedRestaurant(null)
              setMessage('')
            }}
          >
            Home
          </button>

          <button
            className="nav-item"
            onClick={() => {
              setShowCart(false)
              setTrackingOrder(null)
              searchRestaurants()
            }}
          >
            Explore Restaurants
          </button>

          <button className="nav-item" onClick={viewCart}>
            My Cart
          </button>

          <button
            className="nav-item"
            onClick={() => {
              setShowCart(false)
              setSelectedRestaurant(null)
              setTrackingOrder(null)
            }}
          >
            Track Order
          </button>
        </nav>

        <div className="tracking-input">
          <label htmlFor="order-id">Track an order</label>
          <input
            id="order-id"
            type="number"
            min="1"
            placeholder="Enter Order ID"
            value={orderIdInput}
            onChange={e => setOrderIdInput(e.target.value)}
          />
          <button onClick={() => trackOrder(orderIdInput)}>
            Track Order
          </button>
        </div>

        <div className="profile">
          <div className="profile-avatar" aria-hidden="true">TG</div>
          <div>
            <strong>Guest User</strong>
            <small>{token ? 'Profile active' : 'Create your profile'}</small>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="page-header">
          <div>
            <p className="eyebrow">YOUR PERSONAL FOOD ASSISTANT</p>
            <h1>Welcome to Twiggy Genie</h1>
            <p className="header-subtitle">Good food, good mood!</p>
          </div>
          <span className="connection-status">
            <span className="status-dot" />
            {token ? 'Profile active' : 'Welcome'}
          </span>
        </header>

        {!token && (
          <section className="profile-form">
            <div className="section-heading">
              <p className="eyebrow">LET'S GET STARTED</p>
              <h2>Create Your Food Profile</h2>
              <p>Tell us your preferences to find suitable food options.</p>
            </div>

            <div className="form-field">
              <label htmlFor="diet">Diet Preference</label>
              <select id="diet" value={diet} onChange={e => setDiet(e.target.value)}>
                <option value="veg">Vegetarian</option>
                <option value="jain">Jain</option>
                <option value="eggetarian">Eggetarian</option>
                <option value="nonveg">Non-Vegetarian</option>
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="city">City</label>
              <input
                id="city"
                value={city}
                onChange={e => setCity(e.target.value)}
                placeholder="Enter city"
              />
            </div>

            <div className="form-field">
              <label htmlFor="budget">Budget (INR)</label>
              <input
                id="budget"
                type="number"
                min="1"
                value={budget}
                onChange={e => setBudget(e.target.value)}
              />
            </div>

            <div className="form-field">
              <label htmlFor="allergens">Allergens (comma separated)</label>
              <input
                id="allergens"
                value={allergens}
                onChange={e => setAllergens(e.target.value)}
                placeholder="Example: peanuts, milk"
              />
              <small>List any ingredients you need to avoid.</small>
            </div>

            <button className="primary-button create-profile-button" onClick={createProfile}>
              Create Profile
            </button>
          </section>
        )}

        {token && (
          <>
            <section className="welcome-panel">
              <div>
                <p className="eyebrow">FIND YOUR NEXT FAVOURITE</p>
                <h2><span aria-hidden="true">{'\u{1F35C}'}</span> What are you craving today?</h2>
                <p>Search restaurants and discover dishes around you.</p>
              </div>

              <div className="search-bar">
                <input
                  placeholder="Search biryani, pizza, dosa..."
                  value={searchText}
                  onChange={e => setSearchText(e.target.value)}
                  onKeyDown={e => e.key === 'Enter' && searchRestaurants()}
                />
                <button className="primary-button" onClick={searchRestaurants}>
                  Search
                </button>
              </div>
            </section>

            {message && <p className="status-message" role="status">{message}</p>}
            {loading && <p className="loading-message">Loading...</p>}

            {showCart && (
              <section className="content-panel">
                <div className="section-heading">
                  <p className="eyebrow">YOUR SELECTION</p>
                  <h2>My Cart</h2>
                </div>

                {cart?.items?.length ? (
                  <>
                    <div className="item-grid">
                      {cart.items.map(item => (
                        <article className="food-card" key={item.dish_id}>
                          <img
                            src={getDishImage(item.dish_id, item.name, item.veg_type)}
                            alt={item.name}
                            className="food-image"
                          />
                          <div className="food-card-content">
                            <h3>{item.name}</h3>
                            <p>Dish ID: {item.dish_id}</p>
                            <p>Quantity: {item.quantity}</p>
                            <p>Price: {'\u20B9'}{item.price}</p>
                            <p>Subtotal: {'\u20B9'}{item.subtotal}</p>
                            <button className="secondary-button" onClick={() => removeCartItem(item.dish_id)}>
                              Remove
                            </button>
                          </div>
                        </article>
                      ))}
                    </div>

                    <div className="cart-summary">
                      <h2>Total: {'\u20B9'}{cart.total}</h2>
                      <button className="primary-button" onClick={previewOrder}>
                        Confirm Order
                      </button>
                    </div>
                  </>
                ) : (
                  <p className="empty-state">Your cart is empty.</p>
                )}
              </section>
            )}

            {trackingOrder && (
              <section className="content-panel">
                <div className="section-heading">
                  <p className="eyebrow">ORDER UPDATES</p>
                  <h2><span aria-hidden="true">{'\u{1F69A}'}</span> Order Tracking</h2>
                </div>

                <div className="tracking-summary">
                  <h3>Order ID: {trackingOrder.order_id}</h3>
                  <p className="current-status">Current Status: {trackingOrder.status}</p>
                  <p>Total: {'\u20B9'}{trackingOrder.total}</p>
                </div>

                <h3 className="progress-title">Delivery Progress</h3>
                <div className="progress-list">
                  {statusSteps.map((step, index) => {
                    const currentIndex = statusSteps.indexOf(trackingOrder.status)

                    return (
                      <div className={`progress-step ${index <= currentIndex ? 'completed' : ''}`} key={step}>
                        <span className="progress-marker">
                          {index <= currentIndex ? '\u2713' : '\u25CB'}
                        </span>
                        <span>{step.replaceAll('_', ' ')}</span>
                      </div>
                    )
                  })}
                </div>

                <div className="button-row">
                  <button className="secondary-button" onClick={() => trackOrder(trackingOrder.order_id)}>
                    Refresh Tracking
                  </button>
                  <button className="primary-button" onClick={advanceTracking}>
                    Demo: Advance Next Status
                  </button>
                </div>
              </section>
            )}

            {selectedRestaurant && !showCart && !trackingOrder && (
              <section className="content-panel">
                <div className="section-heading">
                  <p className="eyebrow">FRESHLY PREPARED</p>
                  <h2>{selectedRestaurant.name} Menu</h2>
                </div>

                <div className="item-grid">
                  {menu.map(dish => (
                    <article className="food-card" key={dish.id}>
                      <img
                        src={getDishImage(dish.id, dish.name, dish.veg_type)}
                        alt={dish.name}
                        className="food-image"
                      />

                      <div className="food-card-content">
                        <h3>{dish.name}</h3>
                        <p>Dish ID: {dish.id}</p>
                        <p className="food-price">{'\u20B9'}{dish.price}</p>
                        <p>{dish.veg_type}</p>
                        <p><span aria-hidden="true">{'\u2B50'}</span> {dish.rating}</p>
                        <button className="primary-button" onClick={() => addToCart(dish)}>
                          Add to Cart
                        </button>
                      </div>
                    </article>
                  ))}
                </div>
              </section>
            )}

            {!showCart && !trackingOrder && !selectedRestaurant && (
              <section className="content-panel">
                <div className="section-heading">
                  <p className="eyebrow">EXPLORE</p>
                  <h2>Explore Restaurants</h2>
                  <p>Search by dish or browse restaurants in {city}.</p>
                </div>

                {restaurants.length ? (
                  <div className="restaurant-grid">
                    {restaurants.map(restaurant => (
                      <article className="restaurant-card" key={restaurant.id}>
                        <div className="restaurant-card-icon" aria-hidden="true">
                          {'\u{1F37D}'}
                        </div>
                        <div>
                          <h3>{restaurant.name}</h3>
                          <p>{restaurant.city} <span aria-hidden="true">{'\u00B7'}</span> {restaurant.cuisine}</p>
                          <p><span aria-hidden="true">{'\u2B50'}</span> {restaurant.rating}</p>
                        </div>
                        <button className="secondary-button" onClick={() => openMenu(restaurant)}>
                          View Menu
                        </button>
                      </article>
                    ))}
                  </div>
                ) : (
                  <div className="empty-state">
                    <p>No restaurants to display yet.</p>
                    <p>Use the search bar above to find restaurants.</p>
                  </div>
                )}
              </section>
            )}

            {orderResult && (
              <section className="content-panel order-success">
                <p className="eyebrow">THANK YOU</p>
                <h2><span aria-hidden="true">{'\u{1F389}'}</span> Order placed successfully!</h2>
                <h3>Order ID: {orderResult.order_id}</h3>
                <p>Total: {'\u20B9'}{orderResult.total}</p>
                <p>Status: {orderResult.status}</p>
                <button className="primary-button" onClick={() => trackOrder(orderResult.order_id)}>
                  Track This Order
                </button>
              </section>
            )}
          </>
        )}
      </main>
    </div>
  )
}

export default App
