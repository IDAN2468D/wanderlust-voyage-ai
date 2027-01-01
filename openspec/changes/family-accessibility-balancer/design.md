# Design: Family, Stroller & Multi-Generational Accessibility Balancer (Agent #56)

## Architecture & Modularity (`<= 200 LOC` per File)
1. `backend/app/api/family_balancer_schemas.py` (`<= 95 LOC`): Pydantic v2 contracts (`extra="forbid"`).
2. `backend/app/tools/family_accessibility_tools.py` (`<= 200 LOC`): Age-band walking cap calculator, stroller/step-free venue friction detector, and Hebrew family packing/rest checklist generator.
3. `backend/app/api/family_balancer_routes.py` (`<= 140 LOC`): FastAPI router at `/api/v1/trips/family-balance`.
4. `backend/app/bot/handlers/family_balancer_handler.py` (`<= 140 LOC`): Telegram `/family` command formatting RTL energy & accessibility cards.
5. `frontend/components/track-h/FamilyBalancerCard.tsx` (`<= 195 LOC`): Editorial V6 RTL card with age-group selector pills, stroller toggle, and color-coded venue flags.

## Deployment & Resilience
- 100% pure Python deterministic execution; zero external network failures; clean Next.js SSR.
