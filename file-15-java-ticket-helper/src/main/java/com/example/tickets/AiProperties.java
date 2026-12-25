package com.example.tickets;

import jakarta.validation.constraints.NotBlank;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;

/** Settings from application.properties. The app will not start if one is missing. */
@Validated
@ConfigurationProperties("ai")
public record AiProperties(@NotBlank String baseUrl, @NotBlank String model, @NotBlank String apiKey) {

    @Override
    public String toString() {
        return "AiProperties[model=" + model + "]"; // keeps the key out of the logs
    }
}
