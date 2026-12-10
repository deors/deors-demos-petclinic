package org.springframework.samples.petclinic.it;

import static org.junit.Assert.assertEquals;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.util.concurrent.atomic.AtomicReference;

import com.sun.net.httpserver.HttpServer;
import org.junit.Test;
import org.openqa.selenium.htmlunit.HtmlUnitDriver;

public class SeleniumProxyTests {

    @Test
    public void routesHtmlUnitRequestsThroughConfiguredProxy() throws IOException {
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        AtomicReference<String> request = new AtomicReference<String>();
        server.createContext("/", exchange -> {
            request.set(exchange.getRequestURI().toString());
            byte[] body = "<html><title>Proxy test</title></html>".getBytes("UTF-8");
            exchange.sendResponseHeaders(200, body.length);
            exchange.getResponseBody().write(body);
            exchange.close();
        });
        server.start();
        String oldHost = System.getProperty("test.proxy.host");
        String oldPort = System.getProperty("test.proxy.port");
        try {
            System.setProperty("test.proxy.host", "127.0.0.1");
            System.setProperty("test.proxy.port", Integer.toString(server.getAddress().getPort()));
            HtmlUnitDriver driver = SeleniumIntegrationTestBase.createHtmlUnitDriver();
            try {
                driver.get("http://localhost:58080/petclinic/");
                assertEquals("Proxy test", driver.getTitle());
                assertEquals("http://localhost:58080/petclinic/", request.get());
            } finally {
                driver.quit();
            }
        } finally {
            if (oldHost == null) {
                System.clearProperty("test.proxy.host");
            } else {
                System.setProperty("test.proxy.host", oldHost);
            }
            if (oldPort == null) {
                System.clearProperty("test.proxy.port");
            } else {
                System.setProperty("test.proxy.port", oldPort);
            }
            server.stop(0);
        }
    }
}
