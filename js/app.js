// ═════════════════════════════════════════════════════
// UTILITY FUNCTIONS
// ═════════════════════════════════════════════════════

// Fetch with timeout - shows fallback page if server doesn't respond
async function fetchWithTimeout(url, options = {}, timeoutMs = 10000) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, {
      ...options,
      signal: controller.signal,
    });
    clearTimeout(timeout);
    return response;
  } catch (error) {
    clearTimeout(timeout);
    if (error.name === 'AbortError') {
      // Timeout occurred - show fallback page
      console.error('Server request timeout');
      window.location.href = '/timeout.html';
      throw new Error('Request timeout');
    }
    throw error;
  }
}

// ═════════════════════════════════════════════════════
// VALIDATION FUNCTIONS
// ═════════════════════════════════════════════════════

function validatePhoneNumber(phone) {
  // Extract only digits
  const digits = phone.replace(/\D/g, '');

  // Check if valid US phone (10 digits)
  if (digits.length !== 10) {
    return { valid: false, error: 'Phone number must be 10 digits.' };
  }

  // Check if first digit is not 0 or 1 (invalid area codes)
  if (digits[0] === '0' || digits[0] === '1') {
    return { valid: false, error: 'Invalid phone number format.' };
  }

  return { valid: true, error: null };
}

// ═════════════════════════════════════════════════════
// MODAL FUNCTIONS
// ═════════════════════════════════════════════════════

function showThankYouModal() {
  const modal = document.getElementById('thankYouModal');
  if (modal) {
    modal.style.display = 'flex';
  }
}

function closeThankYouModal() {
  const modal = document.getElementById('thankYouModal');
  if (modal) {
    modal.style.display = 'none';
  }
  // Navigate home after delay
  setTimeout(() => {
    app.navigate('#home');
  }, 300);
}

// Close modal when clicking outside
window.addEventListener('click', (e) => {
  const modal = document.getElementById('thankYouModal');
  if (modal && e.target === modal) {
    closeThankYouModal();
  }
});

// Router and App State
const app = {
  currentPage: 'home',
  pages: {},

  async init() {
    this.setupRouter();
    this.loadPages();

    // Check if bookings are enabled
    await this.checkBookingsStatus();

    this.handleRoute(); // Handle initial route on page load
    window.addEventListener('hashchange', () => this.handleRoute());
  },

  async checkBookingsStatus() {
    try {
      const response = await fetch('http://localhost:8001/get-config');
      const config = await response.json();

      this.bookingsEnabled = config.bookings_enabled;
      this.maintenanceMessage = config.maintenance_message || 'Bookings are currently unavailable. Please try again later.';

      if (!this.bookingsEnabled) {
        console.log('Bookings are disabled. Message:', this.maintenanceMessage);
      }
    } catch (error) {
      console.error('Error checking bookings status:', error);
      this.bookingsEnabled = true; // Default to enabled if check fails
    }
  },

  navigate(hash) {
    window.location.hash = hash;
    setTimeout(() => window.scrollTo(0, 0), 0);
  },

  setupRouter() {
    const routes = {
      '#': 'home',
      '#home': 'home',
      '#services': 'home',
      '#about': 'home',
      '#faq': 'home',
      '#policies': 'home',
      '#booking': 'booking'
    };

    this.handleRoute = () => {
      const hash = window.location.hash || '#';
      this.currentPage = routes[hash] || 'home';
      this.render();

      // Scroll to section after render
      setTimeout(() => {
        const sectionId = hash.substring(1) || 'home';
        if (sectionId !== 'booking') {
          const element = document.getElementById(sectionId);
          if (element) {
            element.scrollIntoView({ behavior: 'smooth', block: 'start' });
          }
        }
      }, 100);
    };
  },

  loadPages() {
    this.pages = {
      home: HomePage,
      booking: BookingPage
    };
  },

  render() {
    const appEl = document.getElementById('app');
    const PageClass = this.pages[this.currentPage];
    const page = new PageClass();
    appEl.innerHTML = page.render();
    page.mount();

    // Set default nav link color to white
    const navLinks = document.querySelectorAll('.nav-link');
    navLinks.forEach(link => {
      link.style.color = '#FFFFFF';
    });

    this.setupScrollListener();
  },

  setupScrollListener() {
    window.addEventListener('scroll', () => {
      const nav = document.querySelector('.nav');
      const navLinks = document.querySelectorAll('.nav-link');
      if (!nav) return;

      const scrollY = window.scrollY;
      const servicesSection = document.querySelector('.services-section');

      // Check if we've scrolled past the services section (dark navy section)
      let isOverDarkSection = true;
      if (servicesSection) {
        const sectionTop = servicesSection.offsetTop;
        const sectionBottom = sectionTop + servicesSection.offsetHeight;
        if (scrollY > sectionBottom) {
          isOverDarkSection = false;
        }
      }

      if (isOverDarkSection) {
        // Over dark sections - use white text
        navLinks.forEach(link => {
          link.style.color = '#FFFFFF';
        });
      } else {
        // Over light content sections - use dark blue text
        navLinks.forEach(link => {
          link.style.color = '#003D7A';
        });
      }
    });
  },

};

// Base Page Class
class Page {
  render() {
    return '';
  }

  mount() {
    // Override in child classes
  }

  getNav() {
    return `
      <nav class="nav">
        <div class="nav-logo-container">
          <img src="images/light-touch-logo.png" alt="Light Touch Errands Logo" class="nav-logo-img">
          <span class="nav-logo-text">Light <span class="accent">Touch</span></span>
        </div>
        <div class="nav-links">
          <a href="#home" class="nav-link">Home</a>
          <a href="#services" class="nav-link">Services</a>
          <a href="#about" class="nav-link">About</a>
          <a href="#faq" class="nav-link">FAQ</a>
          <a href="#policies" class="nav-link">Policies</a>
          <a href="#booking" class="nav-link nav-cta">Book Now</a>
        </div>
      </nav>
    `;
  }

  getFooter() {
    return `
      <footer class="footer">
        <div class="container">
          <div class="footer-grid">
            <div>
              <h3 class="footer-brand">Light Touch Errands</h3>
              <p class="footer-desc">Trusted errand service in Princeton, Texas. Direct service from owner Gayleen.</p>
            </div>
            <div>
              <h4 class="footer-title">Services</h4>
              <ul class="footer-list">
                <li><a href="#services">Pharmacy Services</a></li>
                <li><a href="#services">Grocery & Retail Pickups</a></li>
                <li><a href="#services">Gifts & Special Occasions</a></li>
              </ul>
            </div>
            <div>
              <h4 class="footer-title">Legal</h4>
              <ul class="footer-list">
                <li><a href="#" onclick="showPolicyModal('terms')">Terms & Conditions</a></li>
                <li><a href="#" onclick="showPolicyModal('privacy')">Privacy Policy</a></li>
                <li><a href="#" onclick="showPolicyModal('weather')">Weather & Safety</a></li>
                <li><a href="#" onclick="showPolicyModal('cancellation')">Cancellation & Refund</a></li>
                <li><a href="#" onclick="showPolicyModal('scheduling')">Scheduling & Delivery</a></li>
              </ul>
            </div>
            <div>
              <h4 class="footer-title">Contact</h4>
              <ul class="footer-list">
                <li><a href="tel:+1234567890">(123) 456-7890</a></li>
                <li><a href="mailto:gayleen@lighttoucherrands.com">gayleen@lighttoucherrands.com</a></li>
                <li><a href="#booking">Book Now</a></li>
              </ul>
            </div>
          </div>
          <div class="footer-bottom">
            <p>&copy; 2026 Light Touch Errands. All rights reserved.</p>
          </div>
        </div>
      </footer>
    `;
  }
}

// Home Page (One-pager with all sections)
class HomePage extends Page {
  render() {
    return `
      ${this.getNav()}

      <!-- HERO SECTION -->
      <main class="hero" id="home">
        <div class="container hero-container">
          <div class="hero-content">
            <div class="hero-tag">Trusted Local Service</div>
            <h1 class="hero-h1">Your Time is <span class="accent">Valuable</span></h1>
            <p class="hero-sub">Let Gayleen handle your errands. Direct service from the owner, transparent pricing, and genuine care for every customer.</p>

            <form class="hero-form" id="emailForm">
              <input type="email" placeholder="Enter your email" required>
              <button type="submit" class="hero-btn">GET STARTED</button>
            </form>

            <p class="hero-note">📅 Book online anytime · 👤 Direct owner service · ✓ All work personally approved</p>

            <div class="hero-stats">
              <div class="stat">
                <div class="stat-num">20+</div>
                <div class="stat-label">Years Experience</div>
              </div>
              <div class="stat">
                <div class="stat-num">$30</div>
                <div class="stat-label">Starting at</div>
              </div>
              <div class="stat">
                <div class="stat-num">100%</div>
                <div class="stat-label">Owner Approved</div>
              </div>
              <div class="stat">
                <div class="stat-num">Same Day</div>
                <div class="stat-label">Delivery</div>
              </div>
            </div>
          </div>
          <div class="hero-graphic">
            ${this.getHeroGraphic()}
          </div>
        </div>
      </main>

      <!-- VALUES SECTION -->
      <section class="values-section">
        <div class="container">
          <h2 class="section-title">Why Light Touch Errands?</h2>
          <div class="values-grid">
            <div class="value-card">
              <div class="value-graphic">${this.getValueGraphic(1)}</div>
              <h3 class="value-title">Direct Owner Service</h3>
              <p class="value-text">Gayleen personally handles every errand. You know exactly who's helping you.</p>
            </div>
            <div class="value-card">
              <div class="value-graphic">${this.getValueGraphic(2)}</div>
              <h3 class="value-title">Transparent Pricing</h3>
              <p class="value-text">$30-$40 flat rate. No hidden fees, no surprises. Senior discount available.</p>
            </div>
            <div class="value-card">
              <div class="value-graphic">${this.getValueGraphic(3)}</div>
              <h3 class="value-title">Quality Focused</h3>
              <p class="value-text">Limited daily appointments mean proper attention for every customer.</p>
            </div>
          </div>
        </div>
      </section>

      <!-- SERVICES SECTION -->
      <section class="services-section" id="services">
        <div class="container">
          <h2 class="section-title">Our Services</h2>
          <p class="section-subtitle">From pharmacy pickups to house tasks, we handle it all with care and professionalism.</p>

          <div class="services-list" id="servicesList">
            ${this.getServices().map((service, index) => `
              <div class="service-item ${index % 2 === 0 ? 'image-left' : 'image-right'}" data-service-index="${index}">
                <div class="service-image">
                  ${this.getServiceGraphic(service.icon)}
                </div>
                <div class="service-content">
                  <h3 class="service-name">${service.name}</h3>
                  <p class="service-description"></p>
                  <button class="service-btn" onclick="app.navigate('#booking')">Book Now</button>
                </div>
              </div>
            `).join('')}
          </div>
        </div>
      </section>

      <!-- ABOUT SECTION -->
      <section class="about-section" id="about">
        <div class="container">
          <div class="about-grid">
            <div class="about-image">
              <img src="images/gayleen-about.jpg" alt="Gayleen Boren, Founder">
            </div>
            <div class="about-content">
              <h2 class="about-title">About Gayleen</h2>
              <p class="about-intro"><strong>Hi, I'm Gayleen Boren.</strong></p>
              <p class="about-text">I started Light Touch Errands because I believe that sometimes the smallest acts of kindness can make the biggest difference. Life gets busy, and whether you're balancing work, caring for your family, recovering from an illness, or simply managing it all—everyone deserves someone they can count on.</p>

              <p class="about-text">As the owner of Light Touch Errands, I personally complete every errand myself. When you book with me, you know exactly who's serving you. My goal is to provide dependable, honest, and caring service while treating every customer with the same respect and kindness I'd show my own family.</p>

              <p class="about-text">Light Touch Errands is proud to be a locally owned business serving the Princeton community. By focusing on my local neighbors, I'm able to provide better service without the overhead of large delivery companies.</p>

              <div class="about-values">
                <div class="value-item">
                  <div class="value-icon">🛡️</div>
                  <div class="value-label">Honesty</div>
                </div>
                <div class="value-item">
                  <div class="value-icon">⏰</div>
                  <div class="value-label">Dependability</div>
                </div>
                <div class="value-item">
                  <div class="value-icon">❤️</div>
                  <div class="value-label">Respect</div>
                </div>
                <div class="value-item">
                  <div class="value-icon">🤝</div>
                  <div class="value-label">Compassion</div>
                </div>
                <div class="value-item">
                  <div class="value-icon">⭐</div>
                  <div class="value-label">Professionalism</div>
                </div>
                <div class="value-item">
                  <div class="value-icon">👥</div>
                  <div class="value-label">Personal Touch</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- FAQ SECTION -->
      <section class="faq-section" id="faq">
        <div class="container">
          <div class="faq-grid">
            <!-- LEFT COLUMN -->
            <div class="faq-left">
              <div class="faq-badge">FAQ</div>
              <div class="faq-header">
                <h2 class="section-title">Frequently Asked Questions</h2>
                <p class="faq-description">Have questions about Light Touch Errands? We've got answers. If you need more help, reach out directly.</p>
              </div>
              <button class="faq-contact-btn" onclick="window.location.href='tel:+1234567890'">
                <span>📞 Call Us</span>
              </button>
            </div>

            <!-- RIGHT COLUMN - ACCORDION -->
            <div class="faq-right">
              <div class="faq-list">
                ${this.getFAQs().map((faq, i) => `
                  <div class="faq-item" data-index="${i}">
                    <div class="faq-question">
                      <h3>${faq.q}</h3>
                      <span class="faq-toggle">+</span>
                    </div>
                    <div class="faq-answer" style="display: none;">
                      <p>${faq.a}</p>
                    </div>
                  </div>
                `).join('')}
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- POLICIES SECTION -->
      <section class="policies-section" id="policies">
        <div class="container">
          <div class="policies-grid">
            <!-- LEFT COLUMN -->
            <div class="policies-left">
              <div class="policies-badge">POLICIES</div>
              <div class="policies-header">
                <h2 class="section-title">Our Policies</h2>
                <p class="policies-description">Transparency and your peace of mind are important to us. Review our comprehensive policies to understand our commitment to you.</p>
              </div>
            </div>

            <!-- RIGHT COLUMN - CLICKABLE CARDS v2 -->
            <div class="policies-right">
              <div class="policies-list">
                ${this.getPolicies().map((policy, i) => `
                  <div class="policies-item" data-index="${i}" onclick="showPolicyModal('${['terms', 'privacy', 'weather'][i]}')">
                    <div class="policies-card">
                      <h3>✓ ${policy.title}</h3>
                      <span class="policies-arrow">→</span>
                    </div>
                  </div>
                `).join('')}
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- CTA SECTION -->
      <section class="cta-section">
        <div class="cta-section-content">
          <h2>Ready to Reclaim Your Time?</h2>
          <p>Book your first errand service today. Simple, transparent, personal.</p>
          <button class="cta-btn" onclick="app.navigate('#booking')">BOOK NOW</button>
        </div>
        <img src="https://d8j0ntlcm91z4.cloudfront.net/user_3EsRHprF9QDmIHD2FfmN7oMJMRV/hf_20260729_030926_ce08a7b4-f79f-427b-93a8-cb991b4cf62a.png" alt="Friendly errand service helper ready to assist" class="cta-section-image">
      </section>

      ${this.getFooter()}
    `;
  }

  getHeroGraphic() {
    return `
      <img src="https://d8j0ntlcm91z4.cloudfront.net/user_3EsRHprF9QDmIHD2FfmN7oMJMRV/hf_20260727_152317_59d0b7ed-4f04-41c9-8e83-b0ee39d3b1cc.png" alt="Woman delivering groceries and packages" class="hero-img" style="width: 100%; height: auto; border-radius: 16px; box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3);">
    `;
  }

  getValueGraphic(type) {
    const graphics = {
      1: `<svg viewBox="0 0 100 100" class="value-svg">
        <circle cx="50" cy="30" r="20" fill="#ADD8E6"/>
        <rect x="35" y="55" width="30" height="35" fill="#003D7A" rx="3"/>
        <line x1="42" y1="60" x2="58" y2="75" stroke="#ADD8E6" stroke-width="2"/>
      </svg>`,
      2: `<svg viewBox="0 0 100 100" class="value-svg">
        <circle cx="50" cy="50" r="35" fill="none" stroke="#ADD8E6" stroke-width="3"/>
        <text x="50" y="60" text-anchor="middle" font-size="40" fill="#ADD8E6" font-weight="bold">$</text>
      </svg>`,
      3: `<svg viewBox="0 0 100 100" class="value-svg">
        <polygon points="50,15 61,40 88,40 67,57 78,82 50,65 22,82 33,57 12,40 39,40" fill="#ADD8E6"/>
      </svg>`
    };
    return graphics[type];
  }

  getServices() {
    return [
      {
        name: 'Pharmacy Services',
        icon: 'pharmacy',
        description: '<strong>Prescription Pick-Up</strong> - I handle prescription pickups from your pharmacy with care and confidentiality.'
      },
      {
        name: 'Grocery & Retail Pickups',
        icon: 'groceries',
        description: '<strong>Pre-Ordered Grocery Pick-Up & Delivery</strong> · <strong>Retail Order Pick-Up</strong> · <strong>Household Supply Pick-Up</strong> - Pick up your pre-ordered groceries, retail orders, and household supplies.'
      },
      {
        name: 'Gifts & Special Occasions',
        icon: 'delivery',
        description: '<strong>Pre-Ordered Flower Pick-Up</strong> · <strong>Pre-Ordered Gift Pick-Up</strong> · <strong>Birthday, Anniversary & Special Occasion Deliveries</strong> - Make celebrations special with gift deliveries.'
      },
      {
        name: 'Automotive',
        icon: 'errands',
        description: '<strong>Pre-Ordered Auto Parts Pick-Up</strong> - Pick up pre-ordered auto parts from your preferred retailer.'
      },
      {
        name: 'Shipping & Mail',
        icon: 'shipping',
        description: '<strong>Package Pick-Up</strong> · <strong>Mail Pick-Up</strong> · <strong>Post Office Drop-Off</strong> - Handle all your shipping and mail needs.'
      },
      {
        name: 'Household Errands',
        icon: 'house',
        description: '<strong>Dry Cleaning Pick-Up & Drop-Off</strong> · <strong>Library Pick-Up & Returns</strong> · <strong>Other Light-Duty Errands</strong> - Light-duty household tasks within Princeton.'
      }
    ];
  }

  getServiceGraphic(type) {
    const graphics = {
      pharmacy: `<img src="https://d8j0ntlcm91z4.cloudfront.net/user_3EsRHprF9QDmIHD2FfmN7oMJMRV/hf_20260808_023856_c133073f-5bab-4245-b76a-3412aa245dd3.png" alt="Pharmacy Services" class="service-img" style="width: 100%; height: 100%; object-fit: cover;">`,
      groceries: `<img src="https://d8j0ntlcm91z4.cloudfront.net/user_3EsRHprF9QDmIHD2FfmN7oMJMRV/hf_20260727_152318_e07013be-22fb-4d66-9c46-9cc93fa15ed8.png" alt="Grocery & Retail Pickups" class="service-img" style="width: 100%; height: 100%; object-fit: cover;">`,
      errands: `<img src="https://d8j0ntlcm91z4.cloudfront.net/user_3EsRHprF9QDmIHD2FfmN7oMJMRV/hf_20260727_152319_c75abd0e-6b39-44bb-8f1c-739c2cbe1653.png" alt="Automotive Services" class="service-img" style="width: 100%; height: 100%; object-fit: cover;">`,
      shipping: `<img src="https://d8j0ntlcm91z4.cloudfront.net/user_3EsRHprF9QDmIHD2FfmN7oMJMRV/hf_20260808_023127_8ff72f65-a620-428a-b4f5-0ab2a9bee766.png" alt="Shipping & Mail Services" class="service-img" style="width: 100%; height: 100%; object-fit: cover;">`,
      house: `<img src="https://d8j0ntlcm91z4.cloudfront.net/user_3EsRHprF9QDmIHD2FfmN7oMJMRV/hf_20260727_152325_610d78c0-7a68-42b8-966d-87c8790edc6d.png" alt="Household Errands" class="service-img" style="width: 100%; height: 100%; object-fit: cover;">`,
      people: `<img src="https://d8j0ntlcm91z4.cloudfront.net/user_3EsRHprF9QDmIHD2FfmN7oMJMRV/hf_20260727_152325_610d78c0-7a68-42b8-966d-87c8790edc6d.png" alt="Gifts & Special Occasions" class="service-img" style="width: 100%; height: 100%; object-fit: cover;">`,
      delivery: `<img src="https://d8j0ntlcm91z4.cloudfront.net/user_3EsRHprF9QDmIHD2FfmN7oMJMRV/hf_20260808_023127_6c360cea-ce65-4e49-904a-78101c8a0cd2.png" alt="Gifts & Special Occasions" class="service-img" style="width: 100%; height: 100%; object-fit: cover;">`
    };
    return graphics[type] || '';
  }

  getFAQs() {
    return [
      {
        q: 'Do you shop for groceries?',
        a: 'No. I provide pre-ordered grocery pickup and delivery. Simply place and pay for your grocery order with your preferred store, then schedule Light Touch Errands to pick it up and deliver it to you.'
      },
      {
        q: 'Do you pick up prescriptions?',
        a: 'Yes. I provide prescription pickup and delivery services. Some pharmacies may require a completed Prescription Pickup Authorization Form before releasing your medication. Please complete any required authorization before scheduling your pickup.'
      },
      {
        q: 'Do you provide inside delivery?',
        a: 'Yes. If requested, I am happy to bring your groceries, prescriptions, or other light-duty items inside your home using my rolling cart, provided it can be done safely.'
      },
      {
        q: 'What areas do you serve?',
        a: 'I proudly serve Princeton, Texas, within my designated service areas. My website will automatically determine whether your address is within my service area when you place your request.'
      },
      {
        q: 'How do I pay?',
        a: 'Online payment is required when scheduling your service. Secure payment options are available through my website.'
      },
      {
        q: 'Can I cancel my order?',
        a: 'Yes. Orders may be canceled according to my Cancellation and Refund Policy. Once I have begun traveling to your pickup location or started your errand, the service fee is non-refundable.'
      },
      {
        q: 'What types of errands do you provide?',
        a: 'I specialize in light-duty errands, including pre-ordered grocery pickup, pre-ordered prescription pickup, mail and package pickup, dry cleaning pickup, library returns and pickups, household essentials pickup, small retail pickups, and other approved light-duty errands that can be safely completed by one person.'
      },
      {
        q: 'Who will be picking up my order?',
        a: 'At this time, every errand is personally completed by me, Gayleen Boren, owner of Light Touch Errands. As my business grows, I may carefully expand my team while continuing to provide the same dependable, professional, and personal service my customers expect.'
      },
      {
        q: 'Do you deliver furniture or oversized items?',
        a: 'No. Light Touch Errands specializes in light-duty errands. I do not transport furniture, oversized items, hazardous materials, or items requiring more than one person to safely lift or transport.'
      },
      {
        q: 'Why is your business called "Light Touch Errands"?',
        a: 'The name reflects the type of service I provide. I specialize in light-duty errands that make everyday life a little easier while providing dependable, friendly, and personalized service with a caring touch.'
      }
    ];
  }

  getPolicies() {
    return [
      {
        title: 'Terms & Conditions',
        content: `
          <h4>Services</h4>
          <p>Light Touch Errands provides personal errand and concierge services within its designated service area. Services are subject to availability.</p>

          <h4>Customer Responsibilities</h4>
          <p>Customers agree to provide accurate contact information, complete and accurate errand instructions, ensure purchased items are legal and permitted, and be available for contact regarding your service.</p>

          <h4>Payments</h4>
          <p>Payment is due at the time of booking unless other arrangements have been made in advance. Service fees will be clearly communicated and agreed upon before your errand is accepted.</p>

          <h4>Right to Decline Service</h4>
          <p>Light Touch Errands reserves the right to decline or cancel any request that is illegal, unsafe, falls outside the service area, cannot reasonably be completed, or involves abusive or inappropriate behavior.</p>

          <h4>Governing Law</h4>
          <p>These Terms and Conditions shall be governed by and interpreted in accordance with the laws of the State of Texas.</p>
        `
      },
      {
        title: 'Privacy Policy',
        content: `
          <h4>Information I Collect</h4>
          <p>I collect your name, address, phone number, email address, payment information (processed securely), service requests, and errand details.</p>

          <h4>How I Use Your Information</h4>
          <p>Your information is used only to schedule and complete your errands, contact you regarding your service, process payments, provide customer support, and improve my services.</p>

          <h4>Protection of Your Information</h4>
          <p>I take reasonable measures to protect your personal information. Payment information is processed through secure third-party providers and not stored by Light Touch Errands unless required by law.</p>

          <h4>Sharing Your Information</h4>
          <p>I do not sell, rent, or trade your personal information. Information is shared only when necessary to complete your service, process payment, or comply with applicable laws.</p>

          <h4>Your Privacy Rights</h4>
          <p>You may request updates or corrections to your personal information. Reasonable efforts will be made to keep your information accurate and current.</p>
        `
      },
      {
        title: 'Weather & Safety Policy',
        content: `
          <h4>Safety First</h4>
          <p>The safety of my customers and myself is always my highest priority. While I strive to provide dependable service, severe weather may make travel unsafe.</p>

          <h4>Service Suspension</h4>
          <p>Service may be suspended during severe thunderstorms, hail, ice or icy roads, flooding, tornado warnings, or any situation that makes travel unsafe.</p>

          <h4>Notifications & Rescheduling</h4>
          <p>If severe weather affects scheduled service, I will notify you as soon as possible and work with you to reschedule for the next available safe date.</p>

          <h4>Website Scheduling</h4>
          <p>When severe weather requires suspension of service, I may temporarily block that date on the booking calendar. If a date is unavailable, service is not being offered that day for everyone's safety.</p>
        `
      }
    ];
  }

  mount() {
    // Email form
    document.getElementById('emailForm')?.addEventListener('submit', (e) => {
      e.preventDefault();
      const email = e.target.querySelector('input[type="email"]').value;
      console.log('Email signup:', email);
      app.navigate('#booking');
    });

    // Populate service descriptions with HTML
    document.querySelectorAll('.service-item').forEach((item) => {
      const index = parseInt(item.dataset.serviceIndex);
      const service = this.getServices()[index];
      const descEl = item.querySelector('.service-description');
      if (descEl && service) {
        descEl.innerHTML = service.description;
      }
    });

    // FAQ accordion with animations
    document.querySelectorAll('.faq-item').forEach(item => {
      const question = item.querySelector('.faq-question');
      const answer = item.querySelector('.faq-answer');
      const toggle = item.querySelector('.faq-toggle');

      question.addEventListener('click', () => {
        const isOpen = answer.style.display !== 'none';

        if (isOpen) {
          gsap.to(answer, {
            maxHeight: 0,
            opacity: 0,
            duration: 0.4,
            ease: 'power2.in',
            onComplete: () => { answer.style.display = 'none'; }
          });
          toggle.textContent = '+';
        } else {
          answer.style.display = 'block';
          gsap.fromTo(answer,
            { maxHeight: 0, opacity: 0 },
            { maxHeight: 300, opacity: 1, duration: 0.4, ease: 'power2.out' }
          );
          toggle.textContent = '−';
        }
      });
    });

    // Initialize GSAP animations
    this.initAnimations();
  }

  initAnimations() {
    // Scroll progress bar
    const prog = document.createElement('div');
    prog.id = 'scrollProgress';
    prog.style.cssText = 'position:fixed;top:0;left:0;height:3px;background:#87CEEB;z-index:500;width:0%;';
    document.body.insertBefore(prog, document.body.firstChild);

    window.addEventListener('scroll', () => {
      const scrolled = (window.scrollY / (document.documentElement.scrollHeight - window.innerHeight)) * 100;
      prog.style.width = scrolled + '%';
    }, { passive: true });

    // Nav scrolled state
    const nav = document.querySelector('.nav');
    window.addEventListener('scroll', () => {
      nav.style.background = window.scrollY > 60 ? 'rgba(250, 246, 242, 0.94)' : 'transparent';
      nav.style.backdropFilter = window.scrollY > 60 ? 'blur(14px)' : 'none';
      nav.style.boxShadow = window.scrollY > 60 ? '0 1px 0 rgba(135, 206, 235, 0.15)' : 'none';
      document.querySelectorAll('.nav-logo, .nav-links a').forEach(el => {
        el.style.color = window.scrollY > 60 ? 'var(--navy)' : 'rgba(250, 246, 242, 0.85)';
      });
    }, { passive: true });

    // Register GSAP plugin
    gsap.registerPlugin(ScrollTrigger);

    // Section title animations
    document.querySelectorAll('.section-title').forEach(el => {
      gsap.fromTo(el,
        { y: 24, opacity: 0 },
        { y: 0, opacity: 1, duration: 0.7, ease: 'power2.out', clearProps: 'all',
          scrollTrigger: { trigger: el, start: 'top 85%', once: true } }
      );
    });

    // Value cards stagger
    document.querySelectorAll('.value-card').forEach((card, i) => {
      gsap.fromTo(card,
        { y: 32, opacity: 0 },
        { y: 0, opacity: 1, duration: 0.6, ease: 'power2.out', delay: i * 0.1, clearProps: 'all',
          scrollTrigger: { trigger: card, start: 'top 88%', once: true } }
      );
    });

    // Service cards with hover 3D tilt
    document.querySelectorAll('.service-card').forEach((card, i) => {
      gsap.fromTo(card,
        { y: 40, opacity: 0 },
        { y: 0, opacity: 1, duration: 0.65, ease: 'power2.out', delay: i * 0.08, clearProps: 'all',
          scrollTrigger: { trigger: '#services', start: 'top 85%', once: true } }
      );

      // 3D tilt on hover
      card.addEventListener('mousemove', (e) => {
        const r = card.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width - 0.5;
        const y = (e.clientY - r.top) / r.height - 0.5;
        gsap.to(card, {
          rotateY: x * 8,
          rotateX: -y * 5,
          duration: 0.35,
          ease: 'power2.out',
          transformPerspective: 800,
          transformOrigin: 'center center'
        });
      });

      card.addEventListener('mouseleave', () => {
        gsap.to(card, { rotateY: 0, rotateX: 0, duration: 0.55, ease: 'power2.out' });
      });
    });

    // Magnetic button effect
    document.querySelectorAll('.btn-colorful, .btn-gold, .btn-wa-hero, .cta-btn').forEach(btn => {
      btn.addEventListener('mousemove', (e) => {
        const r = btn.getBoundingClientRect();
        const dx = (e.clientX - (r.left + r.width / 2)) * 0.25;
        const dy = (e.clientY - (r.top + r.height / 2)) * 0.25;
        gsap.to(btn, { x: dx, y: dy, duration: 0.3, ease: 'power2.out' });
      });

      btn.addEventListener('mouseleave', () => {
        gsap.to(btn, { x: 0, y: 0, duration: 0.55, ease: 'elastic.out(1, 0.5)' });
      });
    });

    // Hero image parallax
    const heroImg = document.querySelector('.hero-img img');
    if (heroImg) {
      gsap.to(heroImg, {
        yPercent: 12,
        ease: 'none',
        scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true }
      });
    }

    // FAQ items stagger
    document.querySelectorAll('.faq-item').forEach((item, i) => {
      gsap.fromTo(item,
        { x: -20, opacity: 0 },
        { x: 0, opacity: 1, duration: 0.55, ease: 'power2.out', delay: i * 0.08, clearProps: 'all',
          scrollTrigger: { trigger: '#faq', start: 'top 82%', once: true } }
      );
    });

    // Hover animations for nav links
    document.querySelectorAll('.nav-link:not(.nav-cta)').forEach(link => {
      link.addEventListener('mouseenter', () => {
        gsap.to(link, { color: 'var(--accent-bright)', duration: 0.2 });
      });
      link.addEventListener('mouseleave', () => {
        gsap.to(link, { color: 'inherit', duration: 0.2 });
      });
    });
  }
}

// Booking Page with Modern Booking Form
class BookingPage extends Page {
  constructor() {
    super();
    this.state = {
      service: '',
      dateRange: 'Select dates',
      time: 'Select time',
      details: 1,
      name: '',
      email: '',
      phone: ''
    };
  }

  render() {
    return `
      ${this.getNav()}
      <main class="booking-page">
        <div class="container">
          <div class="booking-page-header">
            <div class="booking-header-tagline">YOUR TIME IS VALUABLE</div>
            <h1>Book Your Light Touch Service</h1>
            <p class="booking-header-subtitle">Let Gayleen handle your errands. Direct service from the owner, transparent pricing, and genuine care for every customer.</p>
            <p class="booking-header-confirmation">Fill in your details and Gayleen will get back to you shortly to confirm your booking</p>
          </div>

          <div class="booking-container">
            <form class="booking-form" id="bookingFormModern">
              <!-- Service Selection -->
              <div class="form-section">
                <h3 class="form-section-title">Service Type</h3>
                <div class="service-grid">
                  <label class="service-option">
                    <input type="radio" name="service" value="pharmacy" required>
                    <span>Pharmacy Services</span>
                  </label>
                  <label class="service-option">
                    <input type="radio" name="service" value="groceries">
                    <span>Grocery & Retail Pickups</span>
                  </label>
                  <label class="service-option">
                    <input type="radio" name="service" value="gifts">
                    <span>Gifts & Special Occasions</span>
                  </label>
                  <label class="service-option">
                    <input type="radio" name="service" value="automotive">
                    <span>Automotive</span>
                  </label>
                  <label class="service-option">
                    <input type="radio" name="service" value="shipping">
                    <span>Shipping & Mail</span>
                  </label>
                  <label class="service-option">
                    <input type="radio" name="service" value="household">
                    <span>Household Errands</span>
                  </label>
                </div>
              </div>

              <!-- Date & Time -->
              <div class="form-section">
                <h3 class="form-section-title">When</h3>
                <div class="form-row">
                  <div class="form-group flex-1">
                    <label>Date</label>
                    <input type="date" name="date" class="form-input" required>
                  </div>
                  <div class="form-group flex-1">
                    <label>Time</label>
                    <select name="time" class="form-input" required>
                      <option value="">Select a time slot</option>
                      <option value="8:00 AM">8:00 AM</option>
                      <option value="8:30 AM">8:30 AM</option>
                      <option value="9:00 AM">9:00 AM</option>
                      <option value="9:30 AM">9:30 AM</option>
                      <option value="10:00 AM">10:00 AM</option>
                      <option value="10:30 AM">10:30 AM</option>
                      <option value="11:00 AM">11:00 AM</option>
                      <option value="11:30 AM">11:30 AM</option>
                      <option value="12:00 PM">12:00 PM</option>
                      <option value="12:30 PM">12:30 PM</option>
                      <option value="1:00 PM">1:00 PM</option>
                      <option value="1:30 PM">1:30 PM</option>
                      <option value="2:00 PM">2:00 PM</option>
                      <option value="2:30 PM">2:30 PM</option>
                      <option value="3:00 PM">3:00 PM</option>
                      <option value="3:30 PM">3:30 PM</option>
                      <option value="4:00 PM">4:00 PM</option>
                      <option value="4:30 PM">4:30 PM</option>
                      <option value="5:00 PM">5:00 PM</option>
                      <option value="5:30 PM">5:30 PM</option>
                      <option value="6:00 PM">6:00 PM</option>
                    </select>
                  </div>
                </div>
              </div>

              <!-- Locations -->
              <div class="form-section">
                <h3 class="form-section-title">Details</h3>
                <div class="form-group">
                  <label>Pickup Location *</label>
                  <div class="address-autocomplete-container">
                    <input type="text" id="pickupInput" class="form-input address-input" placeholder="Start typing an address in Princeton, TX..." required>
                    <input type="hidden" name="pickup" id="pickupValue">
                    <ul id="pickupSuggestions" class="address-suggestions"></ul>
                    <span id="pickupError" class="address-error"></span>
                  </div>
                </div>
                <div class="form-group address-line-2">
                  <label>Pickup Location - Line 2 (Apt, Suite, etc.)</label>
                  <input type="text" name="pickupLine2" class="form-input" placeholder="Apartment, Suite, Unit number (optional)">
                </div>
                <div class="form-group">
                  <label>Delivery Location *</label>
                  <div class="address-autocomplete-container">
                    <input type="text" id="deliveryInput" class="form-input address-input" placeholder="Start typing an address in Princeton, TX..." required>
                    <input type="hidden" name="delivery" id="deliveryValue">
                    <ul id="deliverySuggestions" class="address-suggestions"></ul>
                    <span id="deliveryError" class="address-error"></span>
                  </div>
                </div>
                <div class="form-group address-line-2">
                  <label>Delivery Location - Line 2 (Apt, Suite, etc.)</label>
                  <input type="text" name="deliveryLine2" class="form-input" placeholder="Apartment, Suite, Unit number (optional)">
                </div>
                <div class="form-group">
                  <label>Special Instructions</label>
                  <textarea name="details" class="form-input form-textarea" placeholder="Any special instructions..." rows="3"></textarea>
                </div>
              </div>

              <!-- Contact Info -->
              <div class="form-section">
                <h3 class="form-section-title">Your Information</h3>
                <div class="form-group">
                  <label>Full Name *</label>
                  <input type="text" name="name" class="form-input" placeholder="John Doe" required>
                </div>
                <div class="form-row">
                  <div class="form-group flex-1">
                    <label>Email *</label>
                    <input type="email" name="email" class="form-input" placeholder="you@example.com" required>
                  </div>
                  <div class="form-group flex-1">
                    <label>Phone *</label>
                    <input type="tel" name="phone" class="form-input" placeholder="(555) 123-4567" required>
                  </div>
                </div>
              </div>

              <!-- Payment Section -->
              <div class="form-section">
                <h3 class="form-section-title">Payment</h3>
                <div class="payment-info">
                  <div class="payment-method">
                    <h4>Send Payment via Zelle</h4>
                    <div class="payment-details">
                      <div class="payment-detail-row">
                        <span class="payment-label">Phone:</span>
                        <span class="payment-value">9723027205</span>
                      </div>
                    </div>
                  </div>
                </div>

                <div class="form-group">
                  <label>Proof of Zelle Payment *</label>
                  <div class="file-upload-box">
                    <input type="file" id="paymentProof" name="paymentProof" accept="image/*,.pdf" required>
                    <div class="file-upload-content">
                      <div class="file-upload-icon">📸</div>
                      <p>Upload screenshot or PDF of your Zelle confirmation</p>
                      <p class="file-upload-hint">Click to browse or drag and drop</p>
                    </div>
                    <div id="fileName" class="file-name"></div>
                  </div>
                </div>
              </div>

              <!-- Confirmations -->
              <div class="form-section">
                <h3 class="form-section-title">Confirmation</h3>
                <div class="form-group checkbox-group">
                  <label class="checkbox-label">
                    <input type="checkbox" name="termsAccepted" required>
                    <span>I agree to the <a href="#" onclick="showPolicyModal('terms'); return false;">Terms & Conditions</a> *</span>
                  </label>
                </div>
                <div class="form-group checkbox-group">
                  <label class="checkbox-label">
                    <input type="checkbox" name="policiesAccepted" required>
                    <span>I have read and understand the <a href="#" onclick="showPolicyModal('privacy'); return false;">Privacy Policy</a>, <a href="#" onclick="showPolicyModal('weather'); return false;">Weather & Safety Policy</a>, <a href="#" onclick="showPolicyModal('cancellation'); return false;">Cancellation & Refund Policy</a>, and <a href="#" onclick="showPolicyModal('scheduling'); return false;">Scheduling & Delivery Policy</a> *</span>
                  </label>
                </div>
              </div>

              <!-- Submit Button -->
              <button type="submit" class="submit-btn booking-submit">CONFIRM BOOKING</button>
            </form>
          </div>
        </div>
      </main>

      <!-- Thank You Modal -->
      <div id="thankYouModal" class="modal" style="display: none;">
        <div class="modal-content">
          <div class="modal-header">
            <h2>Thank You! 🎉</h2>
          </div>
          <div class="modal-body">
            <p class="modal-message">Thank you for choosing <strong>Light Touch Errands</strong>.</p>
            <p class="modal-message">Gayleen will verify your information and confirm your booking shortly.</p>
            <p class="modal-subtext">You'll receive a confirmation email once your booking is approved.</p>
          </div>
          <div class="modal-footer">
            <button class="modal-btn" onclick="closeThankYouModal()">Back to Home</button>
          </div>
        </div>
      </div>

      ${this.getFooter()}
    `;
  }

  async validateAddressWithPlaceId(placeId) {
    try {
      const response = await fetch('http://localhost:8001/geocode', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ place_id: placeId })
      });

      const result = await response.json();
      if (result.valid) {
        return { valid: true, address: result.address };
      } else {
        return { valid: false, error: result.error };
      }
    } catch (error) {
      console.error('Address validation error:', error);
      return { valid: false, error: 'Address service unavailable. Please try again.' };
    }
  }

  async fetchAddressSuggestions(query) {
    if (query.length < 2) return [];

    try {
      const response = await fetch('http://localhost:8001/suggest', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query })
      });

      if (!response.ok) {
        console.error(`Suggestion error: ${response.status}`);
        return [];
      }

      const data = await response.json();
      return data.suggestions || [];
    } catch (error) {
      console.error('Error fetching address suggestions:', error);
      return [];
    }
  }

  isInPrinceton(address) {
    const addressLower = address.toLowerCase();
    return addressLower.includes('princeton') && (addressLower.includes('texas') || addressLower.includes('tx'));
  }

  setupAddressAutocomplete(inputId, suggestionsId, errorId, hiddenInputId) {
    const input = document.getElementById(inputId);
    const suggestionsList = document.getElementById(suggestionsId);
    const errorSpan = document.getElementById(errorId);
    const hiddenInput = document.getElementById(hiddenInputId);

    let debounceTimer;

    input?.addEventListener('input', (e) => {
      const query = e.target.value;
      errorSpan.textContent = '';
      suggestionsList.innerHTML = '';

      clearTimeout(debounceTimer);

      if (query.length < 3) return;

      debounceTimer = setTimeout(async () => {
        const suggestions = await this.fetchAddressSuggestions(query);

        if (suggestions.length === 0) {
          errorSpan.textContent = '❌ No addresses found in Princeton, TX';
          return;
        }

        suggestions.forEach(suggestion => {
          const li = document.createElement('li');
          li.className = 'suggestion-item';
          li.textContent = suggestion.text;

          li.addEventListener('click', async () => {
            errorSpan.textContent = '⏳ Verifying address...';

            // Validate using place_id for accuracy
            const validation = await this.validateAddressWithPlaceId(suggestion.place_id);

            if (validation.valid) {
              input.value = validation.address;
              hiddenInput.value = validation.address;
              suggestionsList.innerHTML = '';
              errorSpan.textContent = '✓ Address verified (Princeton, TX)';
              setTimeout(() => { errorSpan.textContent = ''; }, 2000);
            } else {
              errorSpan.textContent = '❌ ' + validation.error;
              input.value = '';
              hiddenInput.value = '';
            }
          });

          suggestionsList.appendChild(li);
        });
      }, 300);
    });

    // Close suggestions when clicking outside
    document.addEventListener('click', (e) => {
      if (e.target !== input && e.target !== suggestionsList) {
        suggestionsList.innerHTML = '';
      }
    });
  }

  setupTimeSlotBlocking() {
    const dateInput = document.querySelector('input[name="date"]');
    const timeSelect = document.querySelector('select[name="time"]');

    if (!dateInput || !timeSelect) return;

    dateInput.addEventListener('change', async () => {
      const selectedDate = dateInput.value;

      if (!selectedDate) {
        // Reset all options to enabled
        Array.from(timeSelect.options).forEach(option => {
          if (option.value) option.disabled = false;
        });
        return;
      }

      try {
        // Get booked times for this date
        const response = await fetch('http://localhost:8001/get-booked-times', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ date: selectedDate })
        });

        const result = await response.json();

        if (result.success) {
          const bookedTimes = result.booked_times || [];

          // Enable/disable time options based on booked times
          Array.from(timeSelect.options).forEach(option => {
            if (option.value === '') {
              // Keep placeholder enabled
              option.disabled = false;
            } else if (bookedTimes.includes(option.value)) {
              // Disable booked times
              option.disabled = true;
              option.textContent = option.value + ' (Booked)';
            } else {
              // Enable available times
              option.disabled = false;
              option.textContent = option.value;
            }
          });
        }
      } catch (error) {
        console.error('Error checking booked times:', error);
        // If error, keep all times available
      }
    });
  }

  setupFileUpload() {
    const fileInput = document.getElementById('paymentProof');
    const fileUploadBox = document.querySelector('.file-upload-box');
    const fileNameDisplay = document.getElementById('fileName');

    if (!fileInput || !fileUploadBox) return;

    // Click to open file dialog
    fileUploadBox.addEventListener('click', () => {
      fileInput.click();
    });

    // Handle file selection
    fileInput.addEventListener('change', (e) => {
      const file = e.target.files[0];
      if (file) {
        fileNameDisplay.textContent = `✓ ${file.name}`;
      }
    });

    // Drag and drop functionality
    fileUploadBox.addEventListener('dragover', (e) => {
      e.preventDefault();
      e.stopPropagation();
      fileUploadBox.style.background = 'rgba(173, 216, 230, 0.15)';
      fileUploadBox.style.borderColor = 'rgba(173, 216, 230, 0.8)';
    });

    fileUploadBox.addEventListener('dragleave', (e) => {
      e.preventDefault();
      e.stopPropagation();
      fileUploadBox.style.background = 'rgba(173, 216, 230, 0.05)';
      fileUploadBox.style.borderColor = 'rgba(173, 216, 230, 0.4)';
    });

    fileUploadBox.addEventListener('drop', (e) => {
      e.preventDefault();
      e.stopPropagation();
      fileUploadBox.style.background = 'rgba(173, 216, 230, 0.05)';
      fileUploadBox.style.borderColor = 'rgba(173, 216, 230, 0.4)';

      const files = e.dataTransfer.files;
      if (files.length > 0) {
        fileInput.files = files;
        const file = files[0];
        fileNameDisplay.textContent = `✓ ${file.name}`;
      }
    });
  }

  mount() {
    const form = document.getElementById('bookingFormModern');

    // Check if bookings are enabled
    if (!app.bookingsEnabled) {
      if (form) {
        form.innerHTML = `
          <div style="text-align: center; padding: 60px 20px; background: #fff3cd; border-radius: 8px; margin: 20px 0;">
            <h2 style="color: #856404; margin-bottom: 10px;">⚠️ Bookings Temporarily Unavailable</h2>
            <p style="color: #856404; font-size: 1.1rem;">${app.maintenanceMessage}</p>
            <p style="color: #856404; margin-top: 15px; font-size: 0.95rem;">Please check back later or contact us directly for urgent requests.</p>
          </div>
        `;
      }
      return;
    }

    // Setup address autocomplete for both fields
    this.setupAddressAutocomplete('pickupInput', 'pickupSuggestions', 'pickupError', 'pickupValue');
    this.setupAddressAutocomplete('deliveryInput', 'deliverySuggestions', 'deliveryError', 'deliveryValue');

    // Setup time slot blocking
    this.setupTimeSlotBlocking();

    // Setup file upload
    this.setupFileUpload();

    // Add animations
    gsap.fromTo('.form-section',
      { y: 30, opacity: 0 },
      { y: 0, opacity: 1, duration: 0.6, ease: 'power2.out', stagger: 0.1 }
    );

    form?.addEventListener('submit', async (e) => {
      e.preventDefault();

      const pickupValue = document.getElementById('pickupValue').value;
      const deliveryValue = document.getElementById('deliveryValue').value;
      const paymentProof = document.getElementById('paymentProof').files[0];

      if (!pickupValue) {
        alert('❌ Please select a valid pickup location from the suggestions.');
        return;
      }

      if (!deliveryValue) {
        alert('❌ Please select a valid delivery location from the suggestions.');
        return;
      }

      if (!paymentProof) {
        alert('❌ Please upload proof of Zelle payment (screenshot or PDF).');
        return;
      }

      const formData = new FormData(form);
      const booking = Object.fromEntries(formData);

      // Validate phone number
      const phoneValidation = validatePhoneNumber(booking.phone || '');
      if (!phoneValidation.valid) {
        alert('❌ ' + phoneValidation.error);
        return;
      }

      // Animate button and disable during submission
      const btn = e.target.querySelector('.submit-btn');
      const originalText = btn.textContent;
      btn.disabled = true;
      btn.textContent = 'SUBMITTING...';

      gsap.to(btn, { scale: 0.95, duration: 0.1 });
      setTimeout(() => gsap.to(btn, { scale: 1, duration: 0.2 }), 100);

      try {
        // Combine date and time fields
        const dateTimeStr = booking.date && booking.time
          ? `${booking.date} ${booking.time}`
          : '';

        // Create FormData with file and booking details
        const uploadFormData = new FormData();
        uploadFormData.append('name', booking.name || '');
        uploadFormData.append('email', booking.email || '');
        uploadFormData.append('phone', booking.phone || '');
        uploadFormData.append('service', booking.service || '');
        uploadFormData.append('pickup_address', pickupValue);
        uploadFormData.append('dropoff_address', deliveryValue);
        uploadFormData.append('date_time', dateTimeStr);
        uploadFormData.append('special_instructions', booking.special_instructions || '');
        uploadFormData.append('payment_proof', paymentProof);

        // Send booking to backend
        const response = await fetch('http://localhost:8001/book', {
          method: 'POST',
          body: uploadFormData,
        });

        const result = await response.json();

        if (response.ok && result.success) {
          // Show thank you modal instead of alert
          showThankYouModal();
          form.reset();
          btn.disabled = false;
          btn.textContent = originalText;
        } else {
          alert(`❌ ${result.error || 'Booking submission failed. Please try again.'}`);
          btn.disabled = false;
          btn.textContent = originalText;
        }
      } catch (error) {
        console.error('Booking submission error:', error);
        alert('❌ Network error. Please check your connection and try again.');
        btn.disabled = false;
        btn.textContent = originalText;
      }
    });
  }
}

// Policy Content
const policies = {
  terms: {
    title: 'Terms & Conditions',
    content: `
      <h2>Light Touch Errands Terms and Conditions</h2>
      <h3>Welcome</h3>
      <p>Welcome to Light Touch Errands. By booking a service, you agree to the following Terms and Conditions.</p>

      <h3>Services</h3>
      <p>Light Touch Errands provides personal errand and concierge services within its designated service area. Services are subject to availability.</p>

      <h3>Customer Responsibilities</h3>
      <p>Customers agree to:</p>
      <ul>
        <li>Provide accurate contact information</li>
        <li>Provide complete and accurate errand instructions</li>
        <li>Ensure purchased items are legal and permitted</li>
        <li>Be available if I need to contact you regarding your service</li>
      </ul>

      <h3>Payments</h3>
      <p>Payment is due at the time of booking unless other arrangements have been made in advance. Service fees will be clearly communicated and agreed upon before your errand is accepted.</p>

      <h3>Cancellations and Refunds</h3>
      <p>The Cancellation and Refund Policy applies to all bookings and is incorporated into these Terms and Conditions.</p>

      <h3>Right to Decline Service</h3>
      <p>Light Touch Errands reserves the right to decline or cancel any request that:</p>
      <ul>
        <li>Is illegal or unsafe</li>
        <li>Falls outside the service area</li>
        <li>Cannot reasonably be completed</li>
        <li>Involves abusive, threatening, or inappropriate behavior</li>
      </ul>

      <h3>Customer Property</h3>
      <p>Customers are responsible for ensuring that all items presented for pickup or delivery are legal, safe to transport, and properly packaged when applicable. Light Touch Errands reserves the right to refuse any item that appears unsafe or unsuitable for transport.</p>

      <h3>Limitation of Liability</h3>
      <p>While Light Touch Errands exercises reasonable care in providing every service, I am not responsible for delays or interruptions caused by weather, traffic, road closures, accidents, business operating hours, emergencies, or other circumstances beyond my reasonable control.</p>

      <h3>Governing Law</h3>
      <p>These Terms and Conditions shall be governed by and interpreted in accordance with the laws of the State of Texas.</p>
    `
  },
  privacy: {
    title: 'Privacy Policy',
    content: `
      <h2>Light Touch Errands Privacy Policy</h2>
      <h3>Introduction</h3>
      <p>At Light Touch Errands, your privacy is important. I am committed to protecting your personal information and using it only to provide the services you request.</p>

      <h3>Information I Collect</h3>
      <p>I may collect:</p>
      <ul>
        <li>Your name</li>
        <li>Address</li>
        <li>Phone number</li>
        <li>Email address</li>
        <li>Payment information (processed through secure payment provider)</li>
        <li>Service requests and errand details</li>
        <li>Any additional information you voluntarily provide</li>
      </ul>

      <h3>How I Use Your Information</h3>
      <p>Your information is used only to:</p>
      <ul>
        <li>Schedule and complete your errands</li>
        <li>Contact you regarding your service</li>
        <li>Process payments</li>
        <li>Provide customer support</li>
        <li>Improve my services</li>
      </ul>

      <h3>Protection of Your Information</h3>
      <p>I take reasonable measures to protect your personal information. Payment information is processed through secure third-party payment providers and is not stored by Light Touch Errands unless required by law.</p>

      <h3>Sharing Your Information</h3>
      <p>I do not sell, rent, or trade your personal information. Information is shared only when necessary to complete your requested service, process your payment, or comply with applicable laws.</p>

      <h3>Your Privacy Rights</h3>
      <p>You may request updates or corrections to your personal information by contacting Light Touch Errands. Reasonable efforts will be made to keep your information accurate and current.</p>

      <h3>Changes to This Policy</h3>
      <p>Light Touch Errands reserves the right to update this Privacy Policy at any time. The most current version will be posted on the website.</p>
    `
  },
  weather: {
    title: 'Weather & Safety Policy',
    content: `
      <h2>Weather & Safety Policy</h2>
      <h3>Safety First</h3>
      <p>The safety of my customers and myself is always my highest priority. While I strive to provide dependable service, there may be times when severe weather makes travel unsafe.</p>

      <h3>Service May Be Suspended During:</h3>
      <ul>
        <li>Severe thunderstorms</li>
        <li>Hail</li>
        <li>Ice or icy road conditions</li>
        <li>Flooding</li>
        <li>Tornado warnings or other dangerous weather conditions</li>
        <li>Any situation that makes travel unsafe</li>
      </ul>

      <h3>Notifications and Rescheduling</h3>
      <p>If severe weather affects scheduled service, I will notify you as soon as possible and work with you to reschedule your pickup or delivery for the next available safe date.</p>

      <h3>Website Scheduling</h3>
      <p>When severe weather requires me to suspend service, I may temporarily block that date on the booking calendar. If a date is unavailable, it means service is not being offered that day so that everyone stays safe.</p>

      <p><strong>Thank you for your understanding as we put safety first.</strong></p>
    `
  },
  cancellation: {
    title: 'Cancellation & Refund Policy',
    content: `
      <h2>Cancellation & Refund Policy</h2>

      <p>At Light Touch Errands, we understand that plans can change. Our goal is to be fair to our customers while protecting the time reserved for each scheduled errand.</p>

      <h3>Cancellations Before Service Begins</h3>
      <p>If you need to cancel your scheduled errand, please contact Light Touch Errands as soon as possible.</p>
      <ul>
        <li><strong>Cancellation before the scheduled service date:</strong> A full refund will be provided for the service fee.</li>
        <li><strong>Same-day cancellation before the errand has begun:</strong> A refund may be provided at the discretion of Light Touch Errands, depending on whether time and travel have already been committed to the service.</li>
        <li><strong>After the errand has begun or travel is underway:</strong> The service fee is non-refundable.</li>
      </ul>

      <h3>Store or Pickup Issues</h3>
      <p>Light Touch Errands provides pre-ordered pickup and delivery services only and is not responsible for errors made by the store, pharmacy, retailer, or other third-party business, including incorrect, missing, damaged, or unavailable items.</p>
      <p>Any refund for merchandise or items purchased from a third-party business must be handled directly between the customer and that business. The Light Touch Errands service fee is separate from the cost of the customer's merchandise.</p>

      <h3>Unable to Complete an Errand</h3>
      <p>If Light Touch Errands is unable to complete an accepted errand due to circumstances within our control, the customer will receive a full refund of the service fee.</p>
      <p>If an errand cannot be completed because of circumstances outside our control—such as a store closure, an order not being ready, incorrect pickup information, lack of required authorization, unsafe conditions, or the customer being unavailable—the service fee may be non-refundable.</p>

      <h3>Hazardous Weather</h3>
      <p>If Light Touch Errands cancels a scheduled service because weather or road conditions are considered unsafe, the customer may choose to reschedule the service or receive a full refund of the service fee.</p>

      <h3>Refund Method</h3>
      <p>Approved refunds will be returned using an appropriate available payment method. Processing times may vary depending on the financial institution involved.</p>

      <h3>Our Commitment</h3>
      <p>We want every customer to feel that they have been treated fairly. If an unusual situation occurs, please contact Light Touch Errands so we can review the circumstances and determine the appropriate resolution.</p>

      <p><strong>Light Touch Errands</strong><br>Making your day a little easier one errand at a time.</p>
    `
  },
  scheduling: {
    title: 'Scheduling Pre-Orders & Delivery Windows',
    content: `
      <h2>Scheduling Pre-Orders & Delivery Windows</h2>

      <p>Our delivery time slots represent local delivery windows within Princeton.</p>

      <h3>Pre-Ordered Items</h3>
      <p>For pre-ordered items (such as groceries, prescriptions, retail purchases, or auto parts), please make sure your order has been confirmed and is ready for pickup by the store before your selected delivery window.</p>

      <h3>Unavailable Time Slots or Delayed Orders</h3>
      <p>If your preferred delivery window is unavailable or your order is delayed by the store, please choose the next available delivery time slot. This helps us provide prompt, reliable same-day service to all customers.</p>

      <p><strong>Thank you for helping us serve you and our community efficiently.</strong></p>
    `
  }
};

function showPolicyModal(policyType) {
  const policy = policies[policyType];
  if (!policy) return;

  let modal = document.getElementById('policyModal');
  if (!modal) {
    modal = document.createElement('div');
    modal.id = 'policyModal';
    modal.className = 'policy-modal';
    modal.innerHTML = `
      <div class="policy-modal-content">
        <button class="policy-modal-close" onclick="closePolicyModal()">×</button>
        <div class="policy-modal-body"></div>
      </div>
    `;
    document.body.appendChild(modal);
  }

  modal.querySelector('.policy-modal-body').innerHTML = policy.content;
  modal.style.display = 'flex';
}

function closePolicyModal() {
  const modal = document.getElementById('policyModal');
  if (modal) modal.style.display = 'none';
}

// Close modal when clicking outside
document.addEventListener('click', (e) => {
  const modal = document.getElementById('policyModal');
  if (modal && e.target === modal) {
    closePolicyModal();
  }
});

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => app.init());
