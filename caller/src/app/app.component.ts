import { Component, OnInit, OnDestroy, inject } from '@angular/core'
import { RouterOutlet } from '@angular/router'
import { Subscription } from 'rxjs'
import { WebsocketService } from './services/websocket.service'
import { HashSubmitComponent } from './components/hash-submit/hash-submit.component'
import { ResultsComponent } from './components/results/results.component'
import { StatsComponent } from './components/stats/stats.component'
import { QueueComponent } from './components/queue/queue.component'
import { ModeControlsComponent } from './components/mode-controls/mode-controls.component'

@Component({
    selector: 'app-root',
    standalone: true,
    imports: [
        RouterOutlet,
        HashSubmitComponent,
        ResultsComponent,
        StatsComponent,
        QueueComponent,
        ModeControlsComponent,
    ],
    templateUrl: './app.component.html',
    styleUrl: './app.component.css',
})
export class AppComponent implements OnInit, OnDestroy {
    private ws = inject(WebsocketService)
    connected = false
    private sub = new Subscription()

    ngOnInit(): void {
        this.sub.add(
            this.ws.connected$.subscribe(c => {
                this.connected = c
            })
        )
        this.ws.connect(`ws://${window.location.hostname}:8000`)
    }

    ngOnDestroy(): void {
        this.sub.unsubscribe()
        this.ws.disconnect()
    }
}
