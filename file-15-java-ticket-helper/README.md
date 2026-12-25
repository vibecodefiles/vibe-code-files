# Ticket Helper
A Spring Boot app that reads a support ticket and drafts a reply. It never sends anything.

1. Install Java 25 and Maven.
2. Set `GEMINI_API_KEY`.
3. `mvn spring-boot:run`, then open http://127.0.0.1:8080. `mvn test` runs the tests.

I checked the business rules and the page. I have not run the full app with a live AI service yet. The privacy filter can miss a name, so use invented tickets.
