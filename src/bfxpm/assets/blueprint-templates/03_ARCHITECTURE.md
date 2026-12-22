# Architecture Specification: ExamPrepAI

## 1. Recommended Tech Stack with Reasoning
* **Frontend:** Next.js (React) for server-side rendering, fast page loads, and great SEO optimization.
* **Backend:** Node.js with Express / Next.js API Routes for fast, lightweight API handling.
* **Database & ORM:** PostgreSQL with Prisma ORM for reliable relational data storage (Universities -> Degrees -> Semesters -> Papers).
* **Storage:** AWS S3 / Cloudinary for storing PDF question papers securely.

## 2. Data Flow
1. User enters search parameters on the Frontend.
2. Request hits `/api/v1/search-papers`.
3. Backend queries PostgreSQL database using Prisma.
4. Results are returned as JSON; PDFs are fetched via signed S3 URLs when requested.

## 3. Folder Structure
```text
examprep-ai/
├── src/
│   ├── app/           # Next.js App router pages
│   ├── components/    # Reusable UI components
│   ├── lib/           # Database & utility clients
│   └── server/        # Backend API logic & controllers
├── public/            # Static assets
└── prisma/            # Database schema & migrations