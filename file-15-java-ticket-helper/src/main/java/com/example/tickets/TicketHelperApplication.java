package com.example.tickets;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

@SpringBootApplication
@ConfigurationPropertiesScan
public class TicketHelperApplication {

    public static void main(String[] args) {
        SpringApplication.run(TicketHelperApplication.class, args);
    }
}
