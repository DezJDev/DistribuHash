import { Component, inject } from '@angular/core'
import { WebsocketService } from '../../services/websocket.service'

@Component({
    selector: 'app-mode-controls',
    standalone: true,
    templateUrl: './mode-controls.component.html',
    styleUrl: './mode-controls.component.css',
})
export class ModeControlsComponent {
    private ws = inject(WebsocketService)
    activeMode: string | null = null

    setMode(mode: 'mode_light' | 'mode_medium' | 'mode_heavy'): void {
        this.activeMode = mode
        this.ws.setMode(mode)
    }

    stopAuto(): void {
        this.activeMode = null
        this.ws.stopAuto()
    }

    stopAll(): void {
        this.activeMode = null
        this.ws.stopAll()
    }
}
