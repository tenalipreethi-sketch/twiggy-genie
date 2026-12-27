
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

function getDishImage(dishId, name, vegType = "") {
  const imagePath = `./assets/food/dishes/${dishId}.jpg`

  if (dishImages[imagePath]) {
    return dishImages[imagePath]
  }

  const dish = (name || "").toLowerCase()

  if (dish.includes("biryani")) return biryaniImg
  if (dish.includes("dosa")) return dosaImg
  if (dish.includes("pizza")) return pizzaImg
  if (dish.includes("burger")) return burgerImg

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
        `Order total: â‚¹${data.total}\nPlace this order?`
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
        <h2>ðŸŒ¿ Twiggy Genie</h2>
        <p>Your food, your way.</p>

        <hr />

        <p onClick={() => {
          setShowCart(false)
          setTrackingOrder(null)
          setSelectedRestaurant(null)
        }}>âŒ‚ Home</p>

        <p onClick={() => {
          setShowCart(false)
          setTrackingOrder(null)
          searchRestaurants()
        }}>ðŸ½ Explore Restaurants</p>

        <p onClick={viewCart}>ðŸ›’ My Cart</p>

        <p onClick={() => {
          setShowCart(false)
          setSelectedRestaurant(null)
          setTrackingOrder(null)
        }}>ðŸ“¦ Track Order</p>

        <div className="tracking-input">
          <input
            type="number"
            placeholder="Enter Order ID"
            value={orderIdInput}
            onChange={e => setOrderIdInput(e.target.value)}
          />
          <button onClick={() => trackOrder(orderIdInput)}>
            Track
          </button>
        </div>

        <hr />
        <p>ðŸ‘¤ Guest User</p>
      </aside>

      <main className="main-content">
        <header>
          <h1>Welcome to Twiggy ðŸƒ</h1>
          <p>Good food, good mood!</p>
        </header>

        {!token && (
          <section className="chat-section">
            <h2>Create Your Food Profile</h2>

            <label>Diet Preference</label>
            <select value={diet} onChange={e => setDiet(e.target.value)}>
              <option value="veg">Vegetarian</option>
              <option value="jain">Jain</option>
              <option value="eggetarian">Eggetarian</option>
              <option value="nonveg">Non-Vegetarian</option>
            </select>

            <label>City</label>
            <input
              value={city}
              onChange={e => setCity(e.target.value)}
              placeholder="Enter city"
            />

            <label>Budget</label>
            <input
              type="number"
              value={budget}
              onChange={e => setBudget(e.target.value)}
            />

            <label>Allergens (comma separated)</label>
            <input
              value={allergens}
              onChange={e => setAllergens(e.target.value)}
              placeholder="Example: peanuts, milk"
            />

            <button onClick={createProfile}>Create Profile</button>
          </section>
        )}

        {token && (
          <>
            <section className="welcome">
              <h2>ðŸƒ What are you craving today?</h2>
              <p>Tell Twiggy Genie what you love. We'll help you find it!</p>

              <div className="chat-input">
                <input
                  placeholder="Search biryani, pizza, dosa..."
                  value={searchText}
                  onChange={e => setSearchText(e.target.value)}
                  onKeyDown={e => e.key === 'Enter' && searchRestaurants()}
                />
                <button onClick={searchRestaurants}>Search</button>
              </div>
            </section>

            {message && <p className="message">{message}</p>}

            {loading && <p>Loading...</p>}

            {showCart && (
              <section className="chat-section">
                <h2>ðŸ›’ My Cart</h2>

                {cart?.items?.length ? (
                  <>
                    {cart.items.map(item => (
                      <div className="message" key={item.dish_id}>
                        <img
                          src={getDishImage(item.dish_id, item.name, item.veg_type)}
                          alt={item.name}
                          style={{
                            width: '100%',
                            maxWidth: '240px',
                            height: '150px',
                            objectFit: 'cover',
                            borderRadius: '12px',
                          }}
                        />
                        <h3>{item.name}</h3>
                        <p>Dish ID: {item.dish_id}</p>
                        <p>Quantity: {item.quantity}</p>
                        <p>Price: â‚¹{item.price}</p>
                        <p>Subtotal: â‚¹{item.subtotal}</p>
                        <button onClick={() => removeCartItem(item.dish_id)}>
                          Remove
                        </button>
                      </div>
                    ))}

                    <h2>Total: â‚¹{cart.total}</h2>
                    <button onClick={previewOrder}>Confirm Order</button>
                  </>
                ) : (
                  <p>Your cart is empty.</p>
                )}
              </section>
            )}

            {trackingOrder && (
              <section className="chat-section">
                <h2>ðŸšš Order Tracking</h2>
                <h3>Order ID: {trackingOrder.order_id}</h3>
                <h3>Current Status: {trackingOrder.status}</h3>
                <p>Total: â‚¹{trackingOrder.total}</p>

                <h3>Delivery Progress</h3>

                {statusSteps.map((step, index) => {
                  const currentIndex = statusSteps.indexOf(trackingOrder.status)

                  return (
                    <p key={step}>
                      {index <= currentIndex ? 'âœ…' : 'â—‹'} {step.replaceAll('_', ' ')}
                    </p>
                  )
                })}

                <button onClick={() => trackOrder(trackingOrder.order_id)}>
                  Refresh Tracking
                </button>

                <button onClick={advanceTracking}>
                  Demo: Advance Next Status
                </button>
              </section>
            )}

            {selectedRestaurant && !showCart && !trackingOrder && (
              <section className="chat-section">
                <h2>{selectedRestaurant.name} Menu</h2>

                <div style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
                  gap: '18px',
                }}>
                  {menu.map(dish => (
                    <div
                      className="message"
                      key={dish.id}
                      style={{
                        padding: '12px',
                        borderRadius: '14px',
                        overflow: 'hidden',
                      }}
                    >
                      <img
                        src={getDishImage(dish.id, dish.name, dish.veg_type)}
                        alt={dish.name}
                        style={{
                          width: '100%',
                          height: '170px',
                          objectFit: 'cover',
                          borderRadius: '12px',
                        }}
                      />

                      <h3>{dish.name}</h3>
                      <p>Dish ID: {dish.id}</p>
                      <p>â‚¹{dish.price}</p>
                      <p>{dish.veg_type}</p>
                      <p>â­ {dish.rating}</p>

                      <button onClick={() => addToCart(dish)}>
                        Add to Cart
                      </button>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {!showCart && !trackingOrder && !selectedRestaurant && (
              <section className="chat-section">
                <h2>ðŸ½ Explore Restaurants</h2>

                {restaurants.map(restaurant => (
                  <div className="message" key={restaurant.id}>
                    <h3>{restaurant.name}</h3>
                    <p>{restaurant.city} Â· {restaurant.cuisine}</p>
                    <p>â­ {restaurant.rating}</p>
                    <button onClick={() => openMenu(restaurant)}>
                      View Menu
                    </button>
                  </div>
                ))}
              </section>
            )}

            {orderResult && (
              <section className="chat-section">
                <h2>ðŸŽ‰ Order placed successfully!</h2>
                <h3>Order ID: {orderResult.order_id}</h3>
                <p>Total: â‚¹{orderResult.total}</p>
                <p>Status: {orderResult.status}</p>
                <button onClick={() => trackOrder(orderResult.order_id)}>
                  ðŸšš Track This Order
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


